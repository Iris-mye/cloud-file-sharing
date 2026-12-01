import json
import os
import unittest

os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "3306")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-secret-key-with-at-least-32-characters",
)
os.environ.setdefault("JWT_ALGORITHM", "HS256")
os.environ.setdefault("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
os.environ.setdefault("BCRYPT_ROUNDS", "4")
os.environ.setdefault("CPABE_SETUP_BINARY", "cpabe-setup")
os.environ.setdefault("CPABE_KEYGEN_BINARY", "cpabe-keygen")
os.environ.setdefault("CPABE_ENCRYPT_BINARY", "cpabe-enc")
os.environ.setdefault("CPABE_DECRYPT_BINARY", "cpabe-dec")
os.environ.setdefault("CPABE_COMMAND_TIMEOUT_SECONDS", "30")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.exceptions import CpabePolicyError
from app.core.jwt import jwt_service
from app.main import app
from app.models.user_attribute_revoke import AttributeRevoke
from app.models.user_extra_attribute import UserExtraAttribute
from app.modules.user.models import SystemRole, User
from app.service.file_service import AccessPolicyParser

test_engine = create_engine(
    "sqlite+pysqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(
    bind=test_engine,
    class_=Session,
    expire_on_commit=False,
)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


class UserApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        Base.metadata.create_all(bind=test_engine)
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls) -> None:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)

    def setUp(self) -> None:
        with TestingSession() as db:
            db.query(AttributeRevoke).delete()
            db.query(UserExtraAttribute).delete()
            db.query(User).delete()
            db.commit()

    def test_register_login_and_access_protected_profile(self) -> None:
        registration = self.client.post(
            "/api/v1/users/register",
            json={
                "username": "alice",
                "password": "ExamplePass123",
                "department": "研发部",
                "rank": "工程师",
                "role": "项目成员",
            },
        )
        self.assertEqual(registration.status_code, 201)
        self.assertNotIn("password", registration.json()["data"])
        self.assertEqual(registration.json()["data"]["system_role"], "USER")

        with TestingSession() as db:
            stored_user = db.query(User).filter_by(username="alice").one()
            self.assertNotEqual(stored_user.password, "ExamplePass123")
            self.assertTrue(stored_user.password.startswith("$2"))
            self.assertEqual(
                json.loads(stored_user.abe_private_key)["uid"],
                stored_user.id,
            )

        login = self.client.post(
            "/api/v1/users/login",
            json={"username": "alice", "password": "ExamplePass123"},
        )
        self.assertEqual(login.status_code, 200)
        token = login.json()["data"]["access_token"]

        profile = self.client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.json()["data"]["username"], "alice")

    def test_duplicate_user_and_invalid_password_are_rejected(self) -> None:
        payload = {
            "username": "bob",
            "password": "ExamplePass123",
            "department": "财务部",
            "rank": "专员",
            "role": "项目成员",
        }
        self.assertEqual(
            self.client.post("/api/v1/users/register", json=payload).status_code,
            201,
        )
        duplicate = self.client.post("/api/v1/users/register", json=payload)
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.json()["code"], 40900)

        wrong_password = self.client.post(
            "/api/v1/users/login",
            json={"username": "bob", "password": "WrongPass123"},
        )
        self.assertEqual(wrong_password.status_code, 401)
        self.assertEqual(wrong_password.json()["code"], 40100)

    def test_protected_profile_rejects_missing_token(self) -> None:
        response = self.client.get("/api/v1/users/me")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["code"], 40100)

    def test_uid_is_rejected_from_access_policy(self) -> None:
        with self.assertRaises(CpabePolicyError):
            AccessPolicyParser("(uid:1) AND (department:研发部)").compile()

    def test_admin_can_trace_private_key_uid(self) -> None:
        with TestingSession() as db:
            admin = User(
                username="trace_admin",
                password="unused-password-hash",
                department="信息中心",
                rank="总监",
                role="系统管理员",
                system_role=SystemRole.ADMIN,
            )
            target = User(
                username="trace_target",
                password="unused-password-hash",
                department="研发部",
                rank="经理",
                role="项目成员",
                system_role=SystemRole.USER,
            )
            db.add_all([admin, target])
            db.commit()
            admin_id = admin.id
            target_id = target.id

        private_key_text = json.dumps(
            {
                "mode": "mock",
                "uid": target_id,
                "attributes": {},
            }
        )
        admin_token = jwt_service.issue_access_token(
            admin_id,
            SystemRole.ADMIN.value,
        )
        response = self.client.post(
            "/api/v1/admin/debug/key-trace",
            json={"private_key": private_key_text},
            headers={"Authorization": f"Bearer {admin_token.access_token}"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["user_id"], target_id)

        user_token = jwt_service.issue_access_token(
            target_id,
            SystemRole.USER.value,
        )
        forbidden = self.client.post(
            "/api/v1/admin/debug/key-trace",
            json={"private_key": private_key_text},
            headers={"Authorization": f"Bearer {user_token.access_token}"},
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_current_user_attributes_include_revocation_status(self) -> None:
        with TestingSession() as db:
            user = User(
                username="reader",
                password="unused-password-hash",
                department="研发部",
                rank="工程师",
                role="项目成员",
                abe_private_key=b"test-private-key",
                system_role=SystemRole.USER,
            )
            db.add(user)
            db.flush()
            db.add_all(
                [
                    UserExtraAttribute(
                        user_id=user.id,
                        attr_key="proj",
                        attr_value="自研A项目",
                    ),
                    UserExtraAttribute(
                        user_id=user.id,
                        attr_key="secret",
                        attr_value="一级保密",
                    ),
                    AttributeRevoke(
                        uid=user.id,
                        attr_key="secret",
                        attr_value="一级保密",
                        revoke_admin_id=user.id,
                        is_revoked=True,
                    ),
                ]
            )
            db.commit()
            user_id = user.id

        token = jwt_service.issue_access_token(user_id, SystemRole.USER.value)
        response = self.client.get(
            "/api/v1/users/me/attributes",
            headers={"Authorization": f"Bearer {token.access_token}"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("abe_private_key", response.text)
        attributes = response.json()["data"]
        self.assertEqual(
            {item["attr_key"] for item in attributes["base_attributes"]},
            {"department", "rank", "role"},
        )
        extra_by_value = {
            item["attr_value"]: item for item in attributes["extra_attributes"]
        }
        self.assertEqual(set(extra_by_value), {"自研A项目"})
        self.assertFalse(extra_by_value["自研A项目"]["is_revoked"])
        self.assertNotIn("一级保密", extra_by_value)


if __name__ == "__main__":
    unittest.main()
