"""Typist authentication, private/public custom template storage, and usage credits."""
from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app import db, documents
from app.config import settings
from app.templates_api import validate_custom_structure

SESSION_COOKIE = "sol_session"
_INIT_PATHS: set[str] = set()

router = APIRouter()


def get_db_path(request: Request) -> str:
    path = getattr(request.app.state, "db_path", None) or settings.db_path
    if path not in _INIT_PATHS:
        db.init_db(path)
        if path != ":memory:":
            _INIT_PATHS.add(path)
    return path


def current_typist(request: Request) -> dict | None:
    token = request.cookies.get(SESSION_COOKIE)
    return db.get_typist_by_session(get_db_path(request), token)


def _error(code: str, http_status: int) -> JSONResponse:
    return JSONResponse({"error": code}, status_code=http_status)


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=db.SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        path="/",
    )


class RegisterRequest(BaseModel):
    username: str
    shop_name: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class SaveCustomTemplateRequest(BaseModel):
    template: dict
    visibility: str = "private"


class VisibilityRequest(BaseModel):
    visibility: str


class UseTemplateRequest(BaseModel):
    client_doc_id: str


@router.get("/api/typists/me")
def me(request: Request):
    typist = current_typist(request)
    if not typist:
        return {"typist": None, "templates": []}
    templates = db.list_owner_templates(get_db_path(request), typist["id"])
    return {"typist": typist, "templates": templates}


@router.post("/api/typists/register")
def register(body: RegisterRequest, request: Request):
    path = get_db_path(request)
    try:
        typist = db.register_typist(path, body.username, body.shop_name, body.password)
    except ValueError as error:
        code = str(error)
        status = 409 if code == "username_taken" else 422
        return _error(code, status)
    token = db.create_session(path, typist["id"])
    response = JSONResponse({"typist": typist, "templates": []})
    _set_session_cookie(response, token)
    return response


@router.post("/api/typists/login")
def login(body: LoginRequest, request: Request):
    path = get_db_path(request)
    typist = db.authenticate_typist(path, body.username, body.password)
    if not typist:
        return _error("bad_credentials", 401)
    token = db.create_session(path, typist["id"])
    templates = db.list_owner_templates(path, typist["id"])
    response = JSONResponse({"typist": typist, "templates": templates})
    _set_session_cookie(response, token)
    return response


@router.post("/api/typists/logout")
def logout(request: Request):
    db.delete_session(get_db_path(request), request.cookies.get(SESSION_COOKIE))
    response = JSONResponse({"ok": True})
    response.delete_cookie(SESSION_COOKIE, path="/")
    return response


@router.get("/api/custom-templates")
def list_custom_templates(language: str, request: Request):
    if language not in documents.WORDING:
        return _error("bad_language", 422)
    typist = current_typist(request)
    viewer_id = typist["id"] if typist else None
    return db.list_visible_templates(get_db_path(request), language, viewer_id)


@router.post("/api/custom-templates")
def save_custom_template(body: SaveCustomTemplateRequest, request: Request):
    typist = current_typist(request)
    if not typist:
        return _error("auth_required", 401)
    if body.visibility not in db.ALLOWED_VISIBILITY:
        return _error("invalid_visibility", 422)
    try:
        validate_custom_structure(body.template)
        saved = db.save_template(
            get_db_path(request), typist["id"], body.template, body.visibility
        )
    except PermissionError:
        return _error("not_owner", 403)
    except ValueError as error:
        code = str(error) if str(error) in ("invalid_visibility",) else "invalid_template"
        return _error(code, 422)
    return saved


@router.patch("/api/custom-templates/{template_id}")
def change_visibility(template_id: str, body: VisibilityRequest, request: Request):
    typist = current_typist(request)
    if not typist:
        return _error("auth_required", 401)
    try:
        updated = db.update_template_visibility(
            get_db_path(request), template_id, typist["id"], body.visibility
        )
    except PermissionError:
        return _error("not_owner", 403)
    except ValueError:
        return _error("invalid_visibility", 422)
    if not updated:
        return _error("unknown_document", 404)
    return updated


@router.delete("/api/custom-templates/{template_id}")
def remove_custom_template(template_id: str, request: Request):
    typist = current_typist(request)
    if not typist:
        return _error("auth_required", 401)
    try:
        deleted = db.delete_owned_template(get_db_path(request), template_id, typist["id"])
    except PermissionError:
        return _error("not_owner", 403)
    if not deleted:
        return _error("unknown_document", 404)
    return {"ok": True}


@router.post("/api/custom-templates/{template_id}/use")
def award_usage_credit(template_id: str, body: UseTemplateRequest, request: Request):
    typist = current_typist(request)
    viewer_id = typist["id"] if typist else None
    return db.record_public_usage(
        get_db_path(request), template_id, body.client_doc_id, viewer_id
    )
