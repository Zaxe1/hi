from app import app
from models import db, Product, CartItem, OrderItem

with app.app_context():
    print("Checking for orphaned CartItems...")
    orphaned_cart = CartItem.query.filter(~CartItem.product_id.in_(db.session.query(Product.id))).all()
    if orphaned_cart:
        print(f"Found {len(orphaned_cart)} orphaned CartItems. Deleting...")
        for item in orphaned_cart:
            db.session.delete(item)
        db.session.commit()
    else:
        print("No orphaned CartItems found.")

    print("Checking for orphaned OrderItems...")
    orphaned_order = OrderItem.query.filter(~OrderItem.product_id.in_(db.session.query(Product.id))).all()
    if orphaned_order:
        print(f"Found {len(orphaned_order)} orphaned OrderItems.")
        # We probably shouldn't delete order history, but at least we know the cause.
    else:
        print("No orphaned OrderItems found.")
