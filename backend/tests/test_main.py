"""
Test suite for SupportFlow AI backend.
Tests: auth, order ownership, cancellation, returns, tickets, RAG, admin auth.
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import text

from app.main import app
from app.db.session import Base, get_db
from app.models.user import User, UserRole
from app.models.product import Product
from app.models.order import Order, OrderItem, Payment, OrderStatus, PaymentStatus
from app.core.security import hash_password, create_access_token

# Use SQLite for tests (in-memory)
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db():
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def customer_user(db: AsyncSession):
    user = User(
        name="Test Customer",
        email="customer@test.com",
        password_hash=hash_password("Test1234!"),
        role=UserRole.customer,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest_asyncio.fixture
async def other_user(db: AsyncSession):
    user = User(
        name="Other Customer",
        email="other@test.com",
        password_hash=hash_password("Test1234!"),
        role=UserRole.customer,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest_asyncio.fixture
async def admin_user(db: AsyncSession):
    user = User(
        name="Admin",
        email="admin@test.com",
        password_hash=hash_password("Admin1234!"),
        role=UserRole.admin,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_product(db: AsyncSession):
    product = Product(
        name="Test Product",
        description="A test product",
        category="Electronics",
        price=99.99,
        stock=10,
        sku="TEST-001",
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


@pytest_asyncio.fixture
async def customer_order(db: AsyncSession, customer_user: User, test_product: Product):
    order = Order(
        order_number="ORD-TEST-001",
        user_id=customer_user.id,
        status=OrderStatus.processing,
        total_amount=99.99,
    )
    db.add(order)
    await db.flush()

    item = OrderItem(order_id=order.id, product_id=test_product.id, quantity=1, unit_price=99.99)
    payment = Payment(
        order_id=order.id,
        payment_method="Credit Card",
        payment_status=PaymentStatus.paid,
        transaction_id="TXN001",
        amount=99.99,
    )
    db.add(item)
    db.add(payment)
    await db.commit()
    await db.refresh(order)
    return order


def auth_header(user: User) -> dict:
    token = create_access_token({"sub": str(user.id)})
    return {"Authorization": f"Bearer {token}"}


# ========================
# AUTH TESTS
# ========================

class TestAuth:
    async def test_register_success(self, client: AsyncClient):
        resp = await client.post("/api/auth/register", json={
            "name": "New User",
            "email": "new@test.com",
            "password": "Secure123!",
        })
        assert resp.status_code == 201
        assert "access_token" in resp.json()

    async def test_register_duplicate_email(self, client: AsyncClient, customer_user: User):
        resp = await client.post("/api/auth/register", json={
            "name": "Dup",
            "email": "customer@test.com",
            "password": "Secure123!",
        })
        assert resp.status_code == 400

    async def test_login_success(self, client: AsyncClient, customer_user: User):
        resp = await client.post("/api/auth/login", json={
            "email": "customer@test.com",
            "password": "Test1234!",
        })
        assert resp.status_code == 200
        assert "access_token" in resp.json()

    async def test_login_wrong_password(self, client: AsyncClient, customer_user: User):
        resp = await client.post("/api/auth/login", json={
            "email": "customer@test.com",
            "password": "wrongpassword",
        })
        assert resp.status_code == 401

    async def test_get_me_authenticated(self, client: AsyncClient, customer_user: User):
        resp = await client.get("/api/auth/me", headers=auth_header(customer_user))
        assert resp.status_code == 200
        assert resp.json()["email"] == "customer@test.com"

    async def test_get_me_unauthenticated(self, client: AsyncClient):
        resp = await client.get("/api/auth/me")
        assert resp.status_code == 403  # No auth header


# ========================
# ORDER OWNERSHIP TESTS
# ========================

class TestOrderOwnership:
    async def test_customer_can_see_own_order(
        self, client: AsyncClient, customer_user: User, customer_order: Order
    ):
        resp = await client.get(
            f"/api/orders/{customer_order.order_number}",
            headers=auth_header(customer_user),
        )
        assert resp.status_code == 200
        assert resp.json()["order_number"] == "ORD-TEST-001"

    async def test_customer_cannot_see_other_order(
        self, client: AsyncClient, other_user: User, customer_order: Order
    ):
        """Critical security test: User B cannot access User A's order."""
        resp = await client.get(
            f"/api/orders/{customer_order.order_number}",
            headers=auth_header(other_user),
        )
        assert resp.status_code == 404  # Must not leak existence

    async def test_unauthenticated_order_access(
        self, client: AsyncClient, customer_order: Order
    ):
        resp = await client.get(f"/api/orders/{customer_order.order_number}")
        assert resp.status_code == 403

    async def test_list_orders_scoped_to_user(
        self, client: AsyncClient, customer_user: User, other_user: User, customer_order: Order
    ):
        resp = await client.get("/api/orders", headers=auth_header(other_user))
        assert resp.status_code == 200
        # other_user should see 0 orders (customer_order belongs to customer_user)
        assert len(resp.json()) == 0


# ========================
# CANCELLATION TESTS
# ========================

class TestCancellationEligibility:
    async def test_processing_order_eligible_for_cancellation(
        self, db: AsyncSession, customer_user: User, customer_order: Order
    ):
        from app.ai.tools import check_cancellation_eligibility
        result = await check_cancellation_eligibility("ORD-TEST-001", customer_user, db)
        assert result["eligible_for_cancellation"] is True

    async def test_shipped_order_not_eligible_for_cancellation(
        self, db: AsyncSession, customer_user: User, customer_order: Order
    ):
        customer_order.status = OrderStatus.shipped
        await db.commit()
        from app.ai.tools import check_cancellation_eligibility
        result = await check_cancellation_eligibility("ORD-TEST-001", customer_user, db)
        assert result["eligible_for_cancellation"] is False

    async def test_other_user_cannot_cancel(
        self, db: AsyncSession, other_user: User, customer_order: Order
    ):
        from app.ai.tools import cancel_order
        result = await cancel_order("ORD-TEST-001", other_user, db)
        assert "error" in result


# ========================
# RETURN ELIGIBILITY TESTS
# ========================

class TestReturnEligibility:
    async def test_delivered_order_within_window_eligible(
        self, db: AsyncSession, customer_user: User, customer_order: Order
    ):
        from datetime import datetime, timezone, timedelta
        customer_order.status = OrderStatus.delivered
        customer_order.delivered_at = datetime.now(timezone.utc) - timedelta(days=5)
        await db.commit()

        from app.ai.tools import check_return_eligibility
        result = await check_return_eligibility("ORD-TEST-001", customer_user, db)
        assert result["eligible_for_return"] is True

    async def test_order_outside_return_window_not_eligible(
        self, db: AsyncSession, customer_user: User, customer_order: Order
    ):
        from datetime import datetime, timezone, timedelta
        customer_order.status = OrderStatus.delivered
        customer_order.delivered_at = datetime.now(timezone.utc) - timedelta(days=20)
        await db.commit()

        from app.ai.tools import check_return_eligibility
        result = await check_return_eligibility("ORD-TEST-001", customer_user, db)
        assert result["eligible_for_return"] is False

    async def test_processing_order_not_eligible_for_return(
        self, db: AsyncSession, customer_user: User, customer_order: Order
    ):
        from app.ai.tools import check_return_eligibility
        result = await check_return_eligibility("ORD-TEST-001", customer_user, db)
        assert result["eligible_for_return"] is False


# ========================
# TICKET TESTS
# ========================

class TestTickets:
    async def test_create_ticket(self, client: AsyncClient, customer_user: User):
        resp = await client.post("/api/tickets", json={
            "subject": "Test issue",
            "description": "Something is wrong",
            "category": "order",
            "priority": "medium",
        }, headers=auth_header(customer_user))
        assert resp.status_code == 201
        data = resp.json()
        assert data["subject"] == "Test issue"
        assert data["status"] == "open"

    async def test_customer_can_only_see_own_tickets(
        self, client: AsyncClient, customer_user: User, other_user: User
    ):
        # Create ticket for customer_user
        await client.post("/api/tickets", json={
            "subject": "My issue", "description": "desc", "category": "other", "priority": "low"
        }, headers=auth_header(customer_user))

        # other_user should see 0 tickets
        resp = await client.get("/api/tickets", headers=auth_header(other_user))
        assert resp.json() == []


# ========================
# ADMIN AUTHORIZATION TESTS
# ========================

class TestAdminAuth:
    async def test_customer_cannot_access_admin(
        self, client: AsyncClient, customer_user: User
    ):
        resp = await client.get("/api/admin/analytics", headers=auth_header(customer_user))
        assert resp.status_code == 403

    async def test_admin_can_access_analytics(
        self, client: AsyncClient, admin_user: User
    ):
        resp = await client.get("/api/admin/analytics", headers=auth_header(admin_user))
        assert resp.status_code == 200
        assert "summary" in resp.json()

    async def test_unauthenticated_admin_access(self, client: AsyncClient):
        resp = await client.get("/api/admin/analytics")
        assert resp.status_code == 403
