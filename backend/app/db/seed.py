"""
Database seed script — generates realistic demo data.
Run: python -m app.db.seed

WARNING: Do not run in production automatically.
Dev-only passwords are documented here for demo purposes.
"""
import asyncio
import random
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal, engine, Base
from app.models.user import User, UserRole
from app.models.product import Product
from app.models.order import Order, OrderItem, Payment, OrderStatus, PaymentStatus
from app.models.conversation import Conversation, Message, MessageSender, ConversationStatus, SentimentLabel
from app.models.ticket import SupportTicket, TicketCategory, TicketPriority, TicketStatus
from app.models.return_request import ReturnRequest, ReturnStatus
from app.core.security import hash_password

logger = logging.getLogger(__name__)

# Demo credentials (development-only — never use in production)
DEMO_CUSTOMER_EMAIL = "demo@supportflow.ai"
DEMO_CUSTOMER_PASSWORD = "Demo1234!"
DEMO_ADMIN_EMAIL = "admin@supportflow.ai"
DEMO_ADMIN_PASSWORD = "Admin1234!"


PRODUCTS = [
    {"name": "Wireless Noise-Cancelling Headphones", "category": "Electronics", "price": 149.99, "sku": "ELEC-001", "description": "Premium wireless headphones with 30-hour battery life and active noise cancellation."},
    {"name": "Ergonomic Office Chair", "category": "Furniture", "price": 299.99, "sku": "FURN-001", "description": "Adjustable lumbar support, breathable mesh back, and 5-year warranty."},
    {"name": "Stainless Steel Water Bottle", "category": "Kitchen", "price": 24.99, "sku": "KTCH-001", "description": "32oz insulated bottle keeps drinks cold 24hrs, hot 12hrs."},
    {"name": "Mechanical Keyboard", "category": "Electronics", "price": 89.99, "sku": "ELEC-002", "description": "Compact TKL layout with Cherry MX Blue switches and RGB backlight."},
    {"name": "Running Shoes - Size 10", "category": "Footwear", "price": 74.99, "sku": "FOOT-001", "description": "Lightweight trail running shoes with cushioned sole."},
    {"name": "Yoga Mat Premium", "category": "Sports", "price": 39.99, "sku": "SPRT-001", "description": "6mm thick non-slip yoga mat with carrying strap."},
    {"name": "Portable Bluetooth Speaker", "category": "Electronics", "price": 59.99, "sku": "ELEC-003", "description": "Waterproof speaker with 12-hour playback and 360° sound."},
    {"name": "Coffee Maker 12-Cup", "category": "Kitchen", "price": 49.99, "sku": "KTCH-002", "description": "Programmable drip coffee maker with thermal carafe."},
    {"name": "Standing Desk Converter", "category": "Furniture", "price": 119.99, "sku": "FURN-002", "description": "Height-adjustable desktop converter, holds up to 35 lbs."},
    {"name": "LED Desk Lamp", "category": "Electronics", "price": 34.99, "sku": "ELEC-004", "description": "Touch-controlled lamp with 5 brightness levels and USB charging port."},
    {"name": "Resistance Bands Set", "category": "Sports", "price": 19.99, "sku": "SPRT-002", "description": "5-piece resistance band set with carrying bag."},
    {"name": "Laptop Backpack 15.6\"", "category": "Accessories", "price": 44.99, "sku": "ACCS-001", "description": "Water-resistant laptop backpack with USB charging port and multiple compartments."},
    {"name": "Wireless Charging Pad", "category": "Electronics", "price": 22.99, "sku": "ELEC-005", "description": "15W fast wireless charging pad compatible with all Qi devices."},
    {"name": "Cast Iron Skillet 12\"", "category": "Kitchen", "price": 29.99, "sku": "KTCH-003", "description": "Pre-seasoned cast iron skillet, oven-safe to 500°F."},
    {"name": "Smart Watch Fitness Tracker", "category": "Electronics", "price": 129.99, "sku": "ELEC-006", "description": "Heart rate monitor, GPS, sleep tracking, 7-day battery."},
    {"name": "Electric Kettle 1.7L", "category": "Kitchen", "price": 34.99, "sku": "KTCH-004", "description": "1500W rapid boil kettle with temperature control and keep-warm function."},
    {"name": "Foam Roller", "category": "Sports", "price": 16.99, "sku": "SPRT-003", "description": "High-density foam roller for muscle recovery and myofascial release."},
    {"name": "Bookshelf 5-Tier", "category": "Furniture", "price": 79.99, "sku": "FURN-003", "description": "Industrial style 5-tier bookshelf with metal frame, holds up to 50 lbs per shelf."},
    {"name": "Noise Machine Sleep Aid", "category": "Health", "price": 29.99, "sku": "HLTH-001", "description": "20 non-looping natural sounds with auto-off timer."},
    {"name": "Portable Power Bank 20000mAh", "category": "Electronics", "price": 39.99, "sku": "ELEC-007", "description": "Dual USB-A + USB-C output, 20W fast charge, LED indicator."},
    {"name": "Bamboo Cutting Board Set", "category": "Kitchen", "price": 27.99, "sku": "KTCH-005", "description": "3-piece bamboo cutting board set with juice groove."},
    {"name": "Memory Foam Pillow", "category": "Bedding", "price": 49.99, "sku": "BEDD-001", "description": "Contour memory foam pillow with cooling gel layer, queen size."},
    {"name": "Air Purifier HEPA", "category": "Home", "price": 89.99, "sku": "HOME-001", "description": "True HEPA filter removes 99.97% of particles, covers 300 sq ft."},
    {"name": "Digital Kitchen Scale", "category": "Kitchen", "price": 12.99, "sku": "KTCH-006", "description": "Measures in grams and ounces up to 11 lbs with backlit LCD."},
    {"name": "Dumbbell Set 5-25 lbs", "category": "Sports", "price": 149.99, "sku": "SPRT-004", "description": "Adjustable dumbbell set with storage rack, 5 weight increments."},
]

CUSTOMER_NAMES = [
    "Alex Johnson", "Maria Garcia", "James Smith", "Emily Chen", "Robert Davis",
    "Sarah Wilson", "Michael Brown", "Jessica Martinez", "William Taylor", "Amanda Anderson",
    "Christopher Thomas", "Stephanie Jackson",
]

ORDER_STATUSES_WEIGHTED = [
    OrderStatus.delivered, OrderStatus.delivered, OrderStatus.delivered,
    OrderStatus.shipped, OrderStatus.shipped,
    OrderStatus.processing, OrderStatus.confirmed,
    OrderStatus.out_for_delivery,
    OrderStatus.cancelled,
    OrderStatus.returned, OrderStatus.refunded,
]

PAYMENT_METHODS = ["Credit Card", "PayPal", "Debit Card", "Apple Pay", "Google Pay"]

TICKET_SUBJECTS = [
    "Order not delivered yet",
    "Wrong item received",
    "Product damaged on arrival",
    "Refund not received",
    "How do I return my order?",
    "Cancel my order please",
    "Payment charged twice",
    "Where is my tracking number?",
    "Item missing from order",
    "Product doesn't match description",
]


def random_past_date(days_ago_min: int = 1, days_ago_max: int = 90) -> datetime:
    days = random.randint(days_ago_min, days_ago_max)
    return datetime.now(timezone.utc) - timedelta(days=days)


async def seed_database():
    logger.info("Starting database seed...")

    async with AsyncSessionLocal() as db:
        # Check if already seeded
        result = await db.execute(select(User).where(User.email == DEMO_CUSTOMER_EMAIL))
        if result.scalar_one_or_none():
            logger.info("Database already seeded. Skipping.")
            return

        # --- Create demo accounts ---
        demo_customer = User(
            name="Demo Customer",
            email=DEMO_CUSTOMER_EMAIL,
            password_hash=hash_password(DEMO_CUSTOMER_PASSWORD),
            role=UserRole.customer,
        )
        admin_user = User(
            name="Admin User",
            email=DEMO_ADMIN_EMAIL,
            password_hash=hash_password(DEMO_ADMIN_PASSWORD),
            role=UserRole.admin,
        )
        db.add(demo_customer)
        db.add(admin_user)

        # --- Create regular customers ---
        customers = []
        for i, name in enumerate(CUSTOMER_NAMES):
            first, last = name.split(" ", 1)
            email = f"{first.lower()}.{last.lower().replace(' ', '')}@example.com"
            customer = User(
                name=name,
                email=email,
                password_hash=hash_password("Customer123!"),
                role=UserRole.customer,
            )
            db.add(customer)
            customers.append(customer)

        await db.flush()

        # --- Create products ---
        products = []
        for p in PRODUCTS:
            product = Product(
                name=p["name"],
                description=p["description"],
                category=p["category"],
                price=p["price"],
                stock=random.randint(5, 200),
                sku=p["sku"],
            )
            db.add(product)
            products.append(product)

        await db.flush()

        # --- Create orders ---
        all_customers = [demo_customer] + customers
        orders = []
        order_counter = 1000

        for customer in all_customers:
            num_orders = random.randint(2, 6) if customer != demo_customer else 8

            for _ in range(num_orders):
                order_counter += 1
                order_number = f"ORD-{order_counter}"
                order_date = random_past_date(1, 90)
                status = random.choice(ORDER_STATUSES_WEIGHTED)

                # Determine tracking and delivery dates based on status
                tracking_number = None
                estimated_delivery = None
                delivered_at = None

                if status in [OrderStatus.shipped, OrderStatus.out_for_delivery,
                               OrderStatus.delivered, OrderStatus.returned, OrderStatus.refunded]:
                    tracking_number = f"TRK{random.randint(100000, 999999)}"
                    estimated_delivery = order_date + timedelta(days=random.randint(3, 7))

                if status == OrderStatus.delivered:
                    delivered_at = order_date + timedelta(days=random.randint(2, 6))

                # Pick 1-3 products for the order
                num_items = random.randint(1, 3)
                selected_products = random.sample(products, num_items)
                total = 0.0

                order = Order(
                    order_number=order_number,
                    user_id=customer.id,
                    status=status,
                    total_amount=0,  # Will update
                    tracking_number=tracking_number,
                    estimated_delivery=estimated_delivery,
                    delivered_at=delivered_at,
                    created_at=order_date,
                    updated_at=order_date,
                )
                db.add(order)
                await db.flush()

                for product in selected_products:
                    qty = random.randint(1, 3)
                    price = float(product.price)
                    total += price * qty
                    item = OrderItem(
                        order_id=order.id,
                        product_id=product.id,
                        quantity=qty,
                        unit_price=price,
                    )
                    db.add(item)

                # Update total
                order.total_amount = round(total, 2)

                # Payment
                pay_status = PaymentStatus.paid
                if status == OrderStatus.cancelled:
                    pay_status = PaymentStatus.refunded
                elif status == OrderStatus.refunded:
                    pay_status = PaymentStatus.refunded
                elif status == OrderStatus.processing:
                    pay_status = PaymentStatus.pending

                payment = Payment(
                    order_id=order.id,
                    payment_method=random.choice(PAYMENT_METHODS),
                    payment_status=pay_status,
                    transaction_id=f"TXN{random.randint(1000000, 9999999)}",
                    amount=order.total_amount,
                    created_at=order_date,
                )
                db.add(payment)
                orders.append(order)

        await db.flush()

        # --- Create conversations and messages for demo customer ---
        sample_conversations = [
            {
                "title": "Tracking my order ORD-1001",
                "status": ConversationStatus.resolved,
                "messages": [
                    ("user", "Where is my order ORD-1001?", "order_tracking", "neutral"),
                    ("assistant", "I can see that order ORD-1001 has been shipped with tracking number TRK829201. Estimated delivery is in 2 days.", None, None),
                ],
            },
            {
                "title": "Return policy question",
                "status": ConversationStatus.resolved,
                "messages": [
                    ("user", "What is your return policy?", "policy_question", "neutral"),
                    ("assistant", "You can return most items within 14 days of delivery in original condition. Source: Return Policy.", None, None),
                ],
            },
            {
                "title": "Damaged product received",
                "status": ConversationStatus.escalated,
                "messages": [
                    ("user", "I received a damaged item! This is unacceptable!", "damaged_product", "angry"),
                    ("assistant", "I'm very sorry to hear that. I've created a support ticket TKT-9999 and our team will contact you within 24 hours.", None, None),
                ],
            },
        ]

        for conv_data in sample_conversations:
            conv = Conversation(
                user_id=demo_customer.id,
                title=conv_data["title"],
                status=conv_data["status"],
                created_at=random_past_date(1, 30),
                updated_at=random_past_date(1, 5),
            )
            db.add(conv)
            await db.flush()

            for sender, content, category, sentiment in conv_data["messages"]:
                msg = Message(
                    conversation_id=conv.id,
                    sender=MessageSender(sender),
                    content=content,
                    category=category,
                    sentiment=SentimentLabel(sentiment) if sentiment else None,
                )
                db.add(msg)

        # --- Create sample support tickets ---
        ticket_counter = 1000
        for i in range(15):
            customer = random.choice(all_customers)
            ticket_counter += 1
            ticket = SupportTicket(
                ticket_number=f"TKT-{ticket_counter}",
                user_id=customer.id,
                category=random.choice(list(TicketCategory)),
                priority=random.choice(list(TicketPriority)),
                status=random.choice(list(TicketStatus)),
                subject=random.choice(TICKET_SUBJECTS),
                description=f"Customer reported: {random.choice(TICKET_SUBJECTS)}. Please investigate and resolve.",
                created_at=random_past_date(1, 60),
                updated_at=random_past_date(0, 5),
            )
            db.add(ticket)

        # Demo customer ticket
        demo_ticket = SupportTicket(
            ticket_number="TKT-9999",
            user_id=demo_customer.id,
            category=TicketCategory.damaged_item,
            priority=TicketPriority.high,
            status=TicketStatus.in_progress,
            subject="Damaged product received",
            description="Customer received a damaged Wireless Noise-Cancelling Headphones. Requesting replacement or refund.",
            created_at=random_past_date(3, 5),
            updated_at=random_past_date(0, 2),
        )
        db.add(demo_ticket)

        await db.commit()
        logger.info("✓ Database seeded successfully!")
        logger.info(f"  Demo Customer: {DEMO_CUSTOMER_EMAIL} / {DEMO_CUSTOMER_PASSWORD}")
        logger.info(f"  Admin:         {DEMO_ADMIN_EMAIL} / {DEMO_ADMIN_PASSWORD}")
        logger.info(f"  Products: {len(PRODUCTS)}, Customers: {len(all_customers)}")


async def main():
    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_database()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
