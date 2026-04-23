import json

from decouple import config
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import BooleanField, Exists, OuterRef, Value
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from users.models import Skill

from .decorators import login_required_json
from .forms import ProjectForm
from .models import Project


def _task_version():
    raw = config("TASK_VERSION", default="1")
    s = str(raw).strip()
    return s or "1"


def _pagination_extra(request):
    q = request.GET.copy()
    q.pop("page", None)
    encoded = q.urlencode()
    return f"&{encoded}" if encoded else ""


def project_list(request):
    qs = Project.objects.filter(is_published=True).select_related("owner")
    version = _task_version()
    active_skill = (request.GET.get("skill") or "").strip()

    if request.user.is_authenticated:
        fav_through = get_user_model().favorites.through
        qs = qs.annotate(
            is_favorited=Exists(
                fav_through.objects.filter(
                    user_id=request.user.pk,
                    project_id=OuterRef("pk"),
                ),
            ),
        )

    if active_skill and version == "3":
        qs = qs.filter(required_skills__name__iexact=active_skill).distinct()

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page") or 1)

    ctx = {
        "projects": page_obj.object_list,
        "page_obj": page_obj,
        "pagination_extra": _pagination_extra(request),
        "active_skill": active_skill if version == "3" else "",
        "all_skills": [],
    }
    if version == "3":
        names = list(
            Skill.objects.filter(projects__isnull=False)
            .distinct()
            .values_list("name", flat=True),
        )
        names.sort()
        ctx["all_skills"] = names
    return render(request, "projects/project_list.html", ctx)


@login_required
def favorite_list(request):
    qs = (
        request.user.favorites.filter(is_published=True)
        .select_related("owner")
        .annotate(is_favorited=Value(True, output_field=BooleanField()))
        .order_by("-created_at")
    )
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page") or 1)
    return render(
        request,
        "projects/favorite_projects.html",
        {
            "projects": page_obj.object_list,
            "page_obj": page_obj,
            "pagination_extra": _pagination_extra(request),
        },
    )


def project_detail(request, project_id):
    project = get_object_or_404(
        Project.objects.select_related("owner").prefetch_related(
            "participants",
            "required_skills",
        ),
        pk=project_id,
        is_published=True,
    )
    return render(request, "projects/project-details.html", {"project": project})


@require_GET
def project_skill_autocomplete(request):
    q = request.GET.get("q", "").strip()
    if not q:
        return JsonResponse([], safe=False)
    skills = Skill.objects.filter(name__icontains=q).order_by("name")[:10]
    return JsonResponse(
        [{"id": s.pk, "name": s.name} for s in skills],
        safe=False,
    )


@login_required_json
@require_POST
def project_skill_add(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.id:
        return JsonResponse({"error": "forbidden"}, status=403)
    try:
        data = json.loads(request.body.decode() or "{}")
    except json.JSONDecodeError:
        data = {}
    raw_id = data.get("skill_id")
    name = (data.get("name") or "").strip()
    skill = None
    if raw_id is not None and raw_id != "":
        try:
            skill = get_object_or_404(Skill, pk=int(raw_id))
        except (TypeError, ValueError):
            return JsonResponse({"error": "bad_request"}, status=400)
    elif name:
        skill, _ = Skill.objects.get_or_create(name=name)
    else:
        return JsonResponse({"error": "bad_request"}, status=400)
    if project.required_skills.filter(pk=skill.pk).exists():
        return JsonResponse({"id": skill.pk, "name": skill.name})
    project.required_skills.add(skill)
    return JsonResponse({"id": skill.pk, "name": skill.name})


@login_required_json
@require_POST
def project_skill_remove(request, project_id, skill_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.id:
        return JsonResponse({"error": "forbidden"}, status=403)
    project.required_skills.remove(skill_id)
    return JsonResponse({"status": "ok"})


@login_required
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.is_published = True
            project.save()
            return redirect("projects:project_detail", project_id=project.pk)
    else:
        form = ProjectForm()
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": False},
    )


@login_required
def project_edit(request, project_id):
    project = get_object_or_404(Project, pk=project_id, owner=request.user)
    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:project_detail", project_id=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(
        request,
        "projects/create-project.html",
        {"form": form, "is_edit": True},
    )


@login_required_json
@require_POST
def project_complete(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    if project.owner_id != request.user.id:
        return JsonResponse({"status": "error"}, status=403)
    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok"})


@login_required_json
@require_POST
def toggle_participate(request, project_id):
    project = get_object_or_404(Project, pk=project_id, is_published=True)
    if project.status != Project.STATUS_OPEN:
        return JsonResponse({"status": "error"}, status=400)
    if project.owner_id == request.user.id:
        return JsonResponse({"status": "error"}, status=400)
    if request.user in project.participants.all():
        project.participants.remove(request.user)
        return JsonResponse({"status": "ok", "participant": False})
    project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participant": True})


@login_required_json
@require_POST
def toggle_favorite(request, project_id):
    project = get_object_or_404(Project, pk=project_id, is_published=True)
    if project in request.user.favorites.all():
        request.user.favorites.remove(project)
    else:
        request.user.favorites.add(project)
    return JsonResponse({"status": "ok"})
