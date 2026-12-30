from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_current_user
from app.database.connection import Base
from app.database.dependencies import get_db
from app.main import app
from app.models.entities import (
    Allocation,
    AuditEvent,
    Employee,
    Permission,
    Role,
    RolePermission,
    User,
)


def create_test_database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    Base.metadata.create_all(
        engine,
        tables=[
            Permission.__table__,
            Role.__table__,
            RolePermission.__table__,
            User.__table__,
            Employee.__table__,
            Allocation.__table__,
            AuditEvent.__table__,
        ],
    )

    return engine


def create_user(
    user_id: str,
    username: str,
    role_id: str,
) -> User:
    return User(
        user_id=user_id,
        username=username,
        email=f"{username}@example.com",
        password_hash="test-password-hash",
        role_id=role_id,
        status="active",
    )


def configure_user_with_permission(
    db,
    permission_name: str,
    user_id: str = "user-authorized",
    username: str = "authorized",
):
    role = Role(
        role_id=f"role-{permission_name}",
        role_name="Test Role",
        status="active",
    )

    permission = Permission(
        permission_id=f"permission-{permission_name}",
        permission_name=permission_name,
    )

    db.add_all(
        [
            role,
            permission,
        ]
    )

    db.flush()

    db.add(
        RolePermission(
            role_id=role.role_id,
            permission_id=permission.permission_id,
        )
    )

    user = create_user(
        user_id=user_id,
        username=username,
        role_id=role.role_id,
    )

    db.add(user)
    db.commit()

    return user


def configure_user_without_permission(
    db,
    user_id: str = "user-viewer",
    username: str = "viewer",
):
    role = Role(
        role_id="role-viewer",
        role_name="Viewer",
        status="active",
    )

    permission = Permission(
        permission_id="permission-read-only",
        permission_name="employee.read",
    )

    db.add_all(
        [
            role,
            permission,
        ]
    )

    db.flush()

    db.add(
        RolePermission(
            role_id=role.role_id,
            permission_id=permission.permission_id,
        )
    )

    user = create_user(
        user_id=user_id,
        username=username,
        role_id=role.role_id,
    )

    db.add(user)
    db.commit()

    return user


def apply_user_overrides(db, user):
    def override_get_db():
        yield db

    def override_get_current_user():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[
        get_current_user
    ] = override_get_current_user


def apply_unauthenticated_overrides(db):
    def override_get_db():
        yield db

    def override_get_current_user():
        raise HTTPException(
            status_code=401,
            detail="Not authenticated",
        )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[
        get_current_user
    ] = override_get_current_user


def clear_dependency_overrides():
    app.dependency_overrides.clear()


def test_create_employee_requires_authentication():
    engine = create_test_database()

    with Session(engine) as db:
        apply_unauthenticated_overrides(db)

        client = TestClient(app)

        response = client.post(
            "/api/v1/employees",
            json={
                "employee_code": "AUTH001",
                "name": "Authorization Test",
                "email": "authorization-test@example.com",
            },
        )

        assert response.status_code == 401

    clear_dependency_overrides()


def test_create_employee_allows_user_with_employee_write_permission():
    engine = create_test_database()

    with Session(engine) as db:
        user = configure_user_with_permission(
            db,
            "employee.write",
            user_id="user-admin",
            username="admin",
        )

        apply_user_overrides(
            db,
            user,
        )

        client = TestClient(app)

        response = client.post(
            "/api/v1/employees",
            json={
                "employee_code": "AUTH002",
                "name": "Authorized Employee",
                "email": "authorized@example.com",
            },
        )

        assert response.status_code == 201

        data = response.json()

        assert data["employee_code"] == "AUTH002"
        assert data["name"] == "Authorized Employee"
        assert data["email"] == "authorized@example.com"

    clear_dependency_overrides()


def test_create_employee_rejects_user_without_employee_write_permission():
    engine = create_test_database()

    with Session(engine) as db:
        user = configure_user_without_permission(
            db,
            user_id="user-viewer",
            username="viewer",
        )

        apply_user_overrides(
            db,
            user,
        )

        client = TestClient(app)

        response = client.post(
            "/api/v1/employees",
            json={
                "employee_code": "AUTH003",
                "name": "Unauthorized Employee",
                "email": "unauthorized@example.com",
            },
        )

        assert response.status_code == 403
        assert response.json()["detail"] == (
            "Permission required: employee.write"
        )

    clear_dependency_overrides()


def test_generate_recommendations_are_guest_accessible(monkeypatch):
    engine = create_test_database()

    with Session(engine) as db:
        role = Role(
            role_id="role-guest",
            role_name="Guest",
            status="active",
        )
        guest = User(
            user_id="user-guest",
            username="guest",
            email="guest@example.com",
            password_hash="test-password-hash",
            role_id=role.role_id,
            status="active",
        )
        db.add_all([role, guest])
        db.commit()
        apply_user_overrides(db, guest)

        def fake_generate_recommendations(db, staffing_requirement_id):
            assert staffing_requirement_id == "staffing-001"
            return []

        monkeypatch.setattr(
            "app.api.router.generate_recommendations",
            fake_generate_recommendations,
        )

        client = TestClient(app)
        response = client.post(
            "/api/v1/recommendations",
            json={"staffing_requirement_id": "staffing-001"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["staffing_requirement_id"] == "staffing-001"
        assert data["recommendations"] == []
        assert data["message"] == "No eligible employees found."

    clear_dependency_overrides()


def test_generate_recommendations_rejects_anonymous_request():
    engine = create_test_database()

    with Session(engine) as db:
        apply_unauthenticated_overrides(db)
        client = TestClient(app)
        response = client.post(
            "/api/v1/recommendations",
            json={"staffing_requirement_id": "staffing-001"},
        )
        assert response.status_code == 401

    clear_dependency_overrides()


def test_workforce_read_endpoints_reject_anonymous_requests():
    engine = create_test_database()
    endpoints = [
        ("GET", "/api/v1/employees", None),
        ("GET", "/api/v1/employees/search", None),
        ("GET", "/api/v1/employees/employee-001", None),
        ("GET", "/api/v1/employees/employee-001/utilization", None),
        ("GET", "/api/v1/projects", None),
        ("GET", "/api/v1/projects/search", None),
        ("GET", "/api/v1/projects/project-001", None),
        ("GET", "/api/v1/projects/project-001/employees", None),
        ("GET", "/api/v1/projects/project-001/requirements", None),
        ("GET", "/api/v1/requirements/requirement-001", None),
        ("POST", "/api/v1/recommendations", {"staffing_requirement_id": "requirement-001"}),
    ]

    with Session(engine) as db:
        apply_unauthenticated_overrides(db)
        client = TestClient(app)
        for method, url, payload in endpoints:
            response = client.request(method, url, json=payload)
            assert response.status_code == 401, f"{method} {url}"

    clear_dependency_overrides()


def test_create_allocation_requires_authentication():
    engine = create_test_database()

    with Session(engine) as db:
        apply_unauthenticated_overrides(db)

        client = TestClient(app)

        response = client.post(
            "/api/v1/allocations",
            json={
                "employee_id": "employee-001",
                "project_id": "project-001",
                "allocation_percentage": 50,
                "start_date": "2026-09-20",
            },
        )

        assert response.status_code == 401

    clear_dependency_overrides()


def test_create_allocation_allows_user_with_allocation_write_permission(
    monkeypatch,
):
    engine = create_test_database()

    with Session(engine) as db:
        user = configure_user_with_permission(
            db,
            "allocation.write",
            user_id="user-allocation",
            username="allocation-user",
        )

        apply_user_overrides(
            db,
            user,
        )

        created_at = datetime.now(timezone.utc)

        allocation = SimpleNamespace(
            allocation_id="allocation-auth-001",
            employee_id="employee-001",
            project_id="project-001",
            staffing_requirement_id=None,
            allocation_percentage=50,
            start_date=date(2026, 9, 20),
            end_date=None,
            status="active",
            allocated_by=user.user_id,
            created_at=created_at,
            updated_at=created_at,
        )

        def fake_create_allocation(
            db,
            allocation_data,
        ):
            assert allocation_data.employee_id == (
                "employee-001"
            )
            assert allocation_data.project_id == (
                "project-001"
            )

            return allocation

        monkeypatch.setattr(
            "app.api.router.create_allocation",
            fake_create_allocation,
        )

        client = TestClient(app)

        response = client.post(
            "/api/v1/allocations",
            json={
                "employee_id": "employee-001",
                "project_id": "project-001",
                "allocation_percentage": 50,
                "start_date": "2026-09-20",
            },
        )

        assert response.status_code == 201

        data = response.json()

        assert data["allocation_id"] == (
            "allocation-auth-001"
        )
        assert data["allocation_percentage"] == 50

    clear_dependency_overrides()


def test_create_allocation_rejects_user_without_allocation_write_permission():
    engine = create_test_database()

    with Session(engine) as db:
        user = configure_user_without_permission(
            db,
            user_id="user-no-allocation",
            username="no-allocation",
        )

        apply_user_overrides(
            db,
            user,
        )

        client = TestClient(app)

        response = client.post(
            "/api/v1/allocations",
            json={
                "employee_id": "employee-001",
                "project_id": "project-001",
                "allocation_percentage": 50,
                "start_date": "2026-09-20",
            },
        )

        assert response.status_code == 403
        assert response.json()["detail"] == (
            "Permission required: allocation.write"
        )

    clear_dependency_overrides()


def test_update_allocation_requires_authentication():
    engine = create_test_database()

    with Session(engine) as db:
        apply_unauthenticated_overrides(db)

        client = TestClient(app)

        response = client.put(
            "/api/v1/allocations/allocation-001",
            json={
                "allocation_percentage": 75,
            },
        )

        assert response.status_code == 401

    clear_dependency_overrides()


def test_delete_allocation_requires_authentication():
    engine = create_test_database()

    with Session(engine) as db:
        apply_unauthenticated_overrides(db)

        client = TestClient(app)

        response = client.delete(
            "/api/v1/allocations/allocation-001",
        )

        assert response.status_code == 401

    clear_dependency_overrides()


def configure_guest_user(db):
    role = Role(
        role_id="role-guest-write-restrictions",
        role_name="Guest",
        status="active",
    )
    user = create_user(
        user_id="user-guest-write-restrictions",
        username="guest-write-restrictions",
        role_id=role.role_id,
    )
    db.add_all([role, user])
    db.commit()
    return user


@pytest.mark.parametrize(
    ("method", "url", "payload", "permission"),
    [
        (
            "PUT",
            "/api/v1/employees/employee-001",
            {"name": "Updated Guest Test"},
            "employee.write",
        ),
        (
            "DELETE",
            "/api/v1/employees/employee-001",
            None,
            "employee.write",
        ),
        (
            "POST",
            "/api/v1/projects",
            {
                "project_code": "PRJ-GUEST",
                "project_name": "Guest Test Project",
            },
            "project.write",
        ),
        (
            "PUT",
            "/api/v1/projects/project-001",
            {"project_name": "Updated Guest Project"},
            "project.write",
        ),
        (
            "POST",
            "/api/v1/projects/project-001/requirements",
            {"role_name": "Analyst", "required_quantity": 1},
            "staffing.write",
        ),
        (
            "PUT",
            "/api/v1/requirements/requirement-001",
            {"role_name": "Updated Analyst"},
            "staffing.write",
        ),
    ],
)
def test_guest_cannot_manage_employees_projects_or_staffing_requirements(
    method,
    url,
    payload,
    permission,
):
    engine = create_test_database()

    with Session(engine) as db:
        guest = configure_guest_user(db)
        apply_user_overrides(db, guest)

        client = TestClient(app)
        response = client.request(method, url, json=payload)

        assert response.status_code == 403, f"{method} {url}"
        assert response.json()["detail"] == (
            f"Permission required: {permission}"
        )

    clear_dependency_overrides()


def configure_user_with_role_permissions(
    db,
    role_name: str,
    permission_names: list[str],
):
    role = Role(
        role_id=f"role-{role_name.lower().replace(' ', '-')}",
        role_name=role_name,
        status="active",
    )
    db.add(role)

    for permission_name in permission_names:
        permission = Permission(
            permission_id=f"permission-{role_name}-{permission_name}",
            permission_name=permission_name,
        )
        db.add(permission)
        db.flush()
        db.add(
            RolePermission(
                role_id=role.role_id,
                permission_id=permission.permission_id,
            )
        )

    user = create_user(
        user_id=f"user-{role_name.lower().replace(' ', '-')}",
        username=role_name.lower().replace(" ", "-"),
        role_id=role.role_id,
    )
    db.add(user)
    db.commit()
    return user


@pytest.mark.parametrize(
    ("role_name", "method", "url", "payload", "operation"),
    [
        (
            "Resource Manager",
            "POST",
            "/api/v1/projects",
            {
                "project_code": "PRJ-MGR",
                "project_name": "Manager Project",
            },
            "create_project",
        ),
        (
            "Resource Manager",
            "PUT",
            "/api/v1/projects/project-001",
            {"project_name": "Updated Manager Project"},
            "update_project",
        ),
        (
            "Resource Manager",
            "POST",
            "/api/v1/projects/project-001/requirements",
            {"role_name": "Analyst", "required_quantity": 1},
            "create_requirement",
        ),
        (
            "Resource Manager",
            "PUT",
            "/api/v1/requirements/requirement-001",
            {"role_name": "Updated Analyst"},
            "update_requirement",
        ),
        (
            "Administrator",
            "POST",
            "/api/v1/projects",
            {
                "project_code": "PRJ-ADMIN",
                "project_name": "Administrator Project",
            },
            "create_project",
        ),
        (
            "Administrator",
            "PUT",
            "/api/v1/projects/project-001",
            {"project_name": "Updated Administrator Project"},
            "update_project",
        ),
        (
            "Administrator",
            "POST",
            "/api/v1/projects/project-001/requirements",
            {"role_name": "Analyst", "required_quantity": 1},
            "create_requirement",
        ),
        (
            "Administrator",
            "PUT",
            "/api/v1/requirements/requirement-001",
            {"role_name": "Updated Analyst"},
            "update_requirement",
        ),
    ],
)
def test_manager_and_administrator_can_manage_projects_and_staffing(
    monkeypatch,
    role_name,
    method,
    url,
    payload,
    operation,
):
    engine = create_test_database()
    now = datetime.now(timezone.utc)

    project = SimpleNamespace(
        project_id="project-001",
        project_code="PRJ-001",
        project_name="Test Project",
        client_name=None,
        description=None,
        start_date=None,
        end_date=None,
        status="planned",
        priority="medium",
        created_at=now,
        updated_at=now,
    )

    requirement = SimpleNamespace(
        staffing_requirement_id="requirement-001",
        project_id="project-001",
        role_name="Analyst",
        required_quantity=1,
        required_experience=0,
        required_proficiency=None,
        start_date=None,
        end_date=None,
        priority="medium",
        status="open",
        required_skills=[],
        required_certifications=[],
        created_at=now,
        updated_at=now,
    )

    def fake_create_audit_event(**kwargs):
        return None

    monkeypatch.setattr(
        "app.api.router.create_audit_event",
        fake_create_audit_event,
    )

    if operation == "create_project":
        monkeypatch.setattr(
            "app.api.router.create_project",
            lambda db, data: project,
        )
    elif operation == "update_project":
        monkeypatch.setattr(
            "app.api.router.get_project",
            lambda db, project_id: project,
        )
        monkeypatch.setattr(
            "app.api.router.update_project",
            lambda db, existing, data: project,
        )
    elif operation == "create_requirement":
        monkeypatch.setattr(
            "app.api.router.create_staffing_requirement",
            lambda db, project_id, data: requirement,
        )
    elif operation == "update_requirement":
        monkeypatch.setattr(
            "app.api.router.update_staffing_requirement",
            lambda db, requirement_id, data: requirement,
        )

    with Session(engine) as db:
        user = configure_user_with_role_permissions(
            db,
            role_name,
            ["project.write", "staffing.write"],
        )
        apply_user_overrides(db, user)

        client = TestClient(app)
        response = client.request(method, url, json=payload)

        expected_status = 201 if method == "POST" else 200
        assert response.status_code == expected_status, response.text

        data = response.json()
        if operation in {"create_project", "update_project"}:
            assert data["project_id"] == "project-001"
        else:
            assert data["staffing_requirement_id"] == "requirement-001"

    clear_dependency_overrides()
