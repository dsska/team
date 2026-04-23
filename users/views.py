import json

from decouple import config
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from projects.decorators import login_required_json
from projects.models import Project

from .forms import EmailLoginForm, ProfileEditForm, RegistrationForm
from .models import Skill, User


def _task_version():
    raw = config("TASK_VERSION", default="1")
    s = str(raw).strip()
    return s or "1"


def _pagination_extra(request):
    q = request.GET.copy()
    q.pop("page", None)
    encoded = q.urlencode()
    return f"&{encoded}" if encoded else ""


def participants_list(request):
    qs = User.objects.order_by("-date_joined")
    version = _task_version()
    active_filter = request.GET.get("filter") or ""
    active_skill = (request.GET.get("skill") or "").strip()

    if version != "2" and request.user.is_authenticated and active_filter:
        u = request.user
        if active_filter == "owners-of-favorite-projects":
            author_ids = u.favorites.values_list("owner_id", flat=True).distinct()
            qs = User.objects.filter(pk__in=author_ids).order_by("-date_joined")
        elif active_filter == "owners-of-participating-projects":
            author_ids = (
                Project.objects.filter(participants=u)
                .values_list("owner_id", flat=True)
                .distinct()
            )
            qs = User.objects.filter(pk__in=author_ids).order_by("-date_joined")
        elif active_filter == "interested-in-my-projects":
            my_ids = u.owned_projects.values_list("pk", flat=True)
            qs = (
                User.objects.filter(favorites__in=my_ids)
                .exclude(pk=u.pk)
                .distinct()
                .order_by("-date_joined")
            )
        elif active_filter == "participants-of-my-projects":
            mine = u.owned_projects.all()
            qs = (
                User.objects.filter(joined_projects__in=mine)
                .exclude(pk=u.pk)
                .distinct()
                .order_by("-date_joined")
            )

    if version == "2" and active_skill:
        qs = (
            qs.filter(skills__name__iexact=active_skill)
            .distinct()
            .order_by("-date_joined")
        )

    all_skills = []
    if version == "2":
        all_skills = list(
            Skill.objects.filter(skilled_users__isnull=False)
            .distinct()
            .values_list("name", flat=True),
        )
        all_skills.sort()

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page") or 1)
    return render(
        request,
        "users/participants.html",
        {
            "participants": page_obj.object_list,
            "page_obj": page_obj,
            "active_filter": active_filter if version != "2" else "",
            "active_skill": active_skill,
            "all_skills": all_skills,
            "pagination_extra": _pagination_extra(request),
        },
    )


def register_view(request):
    if request.user.is_authenticated:
        return redirect("projects:project_list")
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("users:login")
    else:
        form = RegistrationForm()
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("projects:project_list")
    if request.method == "POST":
        form = EmailLoginForm(request.POST, request=request)
        if form.is_valid():
            login(request, form.get_user())
            return redirect("projects:project_list")
    else:
        form = EmailLoginForm(request=request)
    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("projects:project_list")


def user_profile(request, user_id):
    user = get_object_or_404(
        User.objects.prefetch_related("owned_projects", "skills"),
        pk=user_id,
    )
    return render(request, "users/user-details.html", {"user": user})


@require_GET
def user_skill_autocomplete(request):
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
def user_skill_add(request, user_id):
    if request.user.pk != user_id:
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
    if request.user.skills.filter(pk=skill.pk).exists():
        return JsonResponse({"id": skill.pk, "name": skill.name})
    request.user.skills.add(skill)
    return JsonResponse({"id": skill.pk, "name": skill.name})


@login_required_json
@require_POST
def user_skill_remove(request, user_id, skill_id):
    if request.user.pk != user_id:
        return JsonResponse({"error": "forbidden"}, status=403)
    request.user.skills.remove(skill_id)
    return JsonResponse({"status": "ok"})


@login_required
def edit_profile(request):
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Профиль сохранён.")
            return redirect("users:user_profile", user_id=request.user.pk)
    else:
        form = ProfileEditForm(instance=request.user)
    return render(
        request,
        "users/edit_profile.html",
        {"form": form, "user": request.user},
    )


@login_required
def change_password(request):
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)
            messages.success(request, "Пароль изменён.")
            return redirect("users:user_profile", user_id=request.user.pk)
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "users/change_password.html", {"form": form})
