import os
from flask import Flask, render_template, url_for, flash, redirect, request
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, User, Product, CartItem, Feedback, Order, OrderItem

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key-for-local-use-only-12345')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---

@app.route("/")
def home():
    return render_template('home.html')

@app.route("/shop")
@login_required
def shop():
    products = Product.query.all()
    return render_template('shop.html', products=products)

@app.route("/about")
def about():
    # Simple About Us page
    return render_template('base.html', content="About Us Content") 

@app.route("/signup", methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user:
            flash('Email already exists.', 'danger')
            return redirect(url_for('signup'))
            
        hashed_password = generate_password_hash(password, method='scrypt')
        
        # Check specific admin credentials
        is_admin = False
        if email == 'admin@gmail.com' and password == '123':
            is_admin = True
            
        new_user = User(username=username, email=email, password=hashed_password, is_admin=is_admin)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Account created! Please login.', 'success')
        return redirect(url_for('login'))
        
    return render_template('signup.html')

@app.route("/login", methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            if user.is_banned:
                 flash('This account has been banned.', 'danger')
                 return redirect(url_for('login'))

            login_user(user)
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('home'))
        else:
            flash('Login Unsuccessful. Please check email and password', 'danger')
            
    return render_template('login.html')

@app.route("/logout")
def logout():
    logout_user()
    return redirect(url_for('home'))

# --- New Features Routes ---

@app.route("/feedback", methods=['GET', 'POST'])
@login_required
def feedback():
    if request.method == 'POST':
        content = request.form.get('content')
        if content:
            new_feedback = Feedback(user_id=current_user.id, content=content)
            db.session.add(new_feedback)
            db.session.commit()
            flash('Thank you for your feedback!', 'success')
            return redirect(url_for('home'))
            
    return render_template('feedback.html')

@app.route("/account", methods=['GET', 'POST'])
@login_required
def account():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Check if username exists (and not the current user's)
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != current_user.id:
            flash('Username already taken.', 'danger')
            return redirect(url_for('account'))
            
        current_user.username = username
        
        if password: 
            # Only update password if provided
            current_user.password = generate_password_hash(password, method='scrypt')
            
        db.session.commit()
        flash('Account details updated!', 'success')
        return redirect(url_for('account'))
        
    return render_template('account.html')

# --- Admin Routes ---

@app.route("/admin")
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    return render_template('admin/dashboard.html')

@app.route("/admin/add_product", methods=['GET', 'POST'])
@login_required
def add_product():
    if not current_user.is_admin:
        return redirect(url_for('home'))
        
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = request.form.get('price')
        image = request.files['image']
        
        if image:
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
            new_product = Product(name=name, description=description, price=price, image_file=filename)
            db.session.add(new_product)
            db.session.commit()
            flash('Product added!', 'success')
            return redirect(url_for('admin_dashboard'))
            
    return render_template('admin/add_product.html')

@app.route("/admin/edit_product/<int:product_id>", methods=['GET', 'POST'])
@login_required
def edit_product(product_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
        
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.price = request.form.get('price')
        
        image = request.files.get('image')
        if image:
            filename = secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            product.image_file = filename
            
        db.session.commit()
        flash('Product updated!', 'success')
        return redirect(url_for('shop'))
        
    return render_template('admin/edit_product.html', product=product)

@app.route("/admin/delete_product/<int:product_id>", methods=['POST'])
@login_required
def delete_product(product_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
    product = Product.query.get_or_404(product_id)
    
    # Delete associated cart items first to maintain data integrity
    CartItem.query.filter_by(product_id=product_id).delete()
    
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted!', 'success')
    return redirect(url_for('shop'))

@app.route("/admin/users")
@login_required
def admin_users():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@app.route("/admin/ban_user/<int:user_id>")
@login_required
def ban_user(user_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
    user = User.query.get_or_404(user_id)
    user.is_banned = not user.is_banned # Toggle ban
    db.session.commit()
    status = "banned" if user.is_banned else "unbanned"
    flash(f'User {status}!', 'info')
    return redirect(url_for('admin_users'))

@app.route("/admin/delete_user/<int:user_id>")
@login_required
def delete_user(user_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash('User deleted!', 'success')
    return redirect(url_for('admin_users'))

@app.route("/admin/comments")
@login_required
def admin_comments():
    if not current_user.is_admin:
        return redirect(url_for('home'))
    comments = Feedback.query.order_by(Feedback.created_at.desc()).all()
    return render_template('admin/comments.html', comments=comments)

@app.route("/admin/delete_comment/<int:comment_id>", methods=['POST'])
@login_required
def delete_comment(comment_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
    comment = Feedback.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    flash('Comment deleted.', 'success')
    return redirect(url_for('admin_comments'))

# --- Cart ---
@app.route("/add_to_cart/<int:product_id>")
@login_required
def add_to_cart(product_id):
    cart_item = CartItem.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if cart_item:
        cart_item.quantity += 1
    else:
        new_item = CartItem(user_id=current_user.id, product_id=product_id)
        db.session.add(new_item)
    db.session.commit()
    flash('Added to cart!', 'success')
    return redirect(url_for('shop'))

@app.route("/cart")
@login_required
def cart():
    items = CartItem.query.filter_by(user_id=current_user.id).all()
    total = sum(item.product.price * item.quantity for item in items)
    return render_template('cart.html', items=items, total=total)

@app.route("/update_cart/<int:item_id>/<string:action>")
@login_required
def update_cart(item_id, action):
    cart_item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        
    if action == 'increase':
        cart_item.quantity += 1
    elif action == 'decrease':
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
        else:
            db.session.delete(cart_item)
            
    db.session.commit()
    return redirect(url_for('cart'))

@app.route("/remove_from_cart/<int:item_id>")
@login_required
def remove_from_cart(item_id):
    cart_item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        
    db.session.delete(cart_item)
    db.session.commit()
    flash('Item removed from cart.', 'info')
    return redirect(url_for('cart'))

@app.route("/checkout", methods=['GET', 'POST'])
@login_required
def checkout():
    items = CartItem.query.filter_by(user_id=current_user.id).all()
    if not items:
        flash('Your cart is empty.', 'warning')
        return redirect(url_for('shop'))
        
    total = sum(item.product.price * item.quantity for item in items)
    
    if request.method == 'POST':
        real_name = request.form.get('real_name')
        address = request.form.get('address')
        phone = request.form.get('phone')
        image = request.files['transfer_image']
        
        if image:
            filename = secure_filename(image.filename)
            # Store in a dedicated 'payments' folder or just 'uploads'
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
            new_order = Order(
                user_id=current_user.id,
                real_name=real_name,
                address=address,
                phone=phone,
                transfer_image=filename,
                total_price=total
            )
            db.session.add(new_order)
            
            # Move cart items to order items
            for item in items:
                order_item = OrderItem(
                    order=new_order,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    price=item.product.price
                )
                db.session.add(order_item)
                db.session.delete(item) # Clear cart
                
            db.session.commit()
            flash('Order placed successfully! Waiting for admin approval.', 'success')
            return redirect(url_for('user_orders'))
            
    return render_template('checkout.html', items=items, total=total)

@app.route("/my_orders")
@login_required
def user_orders():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('user_orders.html', orders=orders)

# --- Admin Order Management ---

@app.route("/admin/orders")
@login_required
def admin_orders():
    if not current_user.is_admin:
        return redirect(url_for('home'))
        
    status_filter = request.args.get('status')
    query = Order.query
    
    if status_filter == 'Accepted':
        query = query.filter_by(status='Accepted')
    elif status_filter == 'Declined':
        query = query.filter_by(status='Declined')
    elif status_filter == 'Pending':
        query = query.filter_by(status='Pending')
        
    orders = query.order_by(Order.created_at.desc()).all()
    return render_template('admin/orders.html', orders=orders, current_filter=status_filter)

@app.route("/admin/delete_order/<int:order_id>", methods=['POST'])
@login_required
def delete_order(order_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
        
    order = Order.query.get_or_404(order_id)
    db.session.delete(order)
    db.session.commit()
    flash('Order deleted successfully.', 'success')
    return redirect(url_for('admin_orders'))

@app.route("/admin/manage_order/<int:order_id>", methods=['GET', 'POST'])
@login_required
def manage_order(order_id):
    if not current_user.is_admin:
        return redirect(url_for('home'))
        
    order = Order.query.get_or_404(order_id)
    if request.method == 'POST':
        action = request.form.get('action')
        reach_day = request.form.get('reach_day')
        description = request.form.get('description')
        
        if action == 'accept':
            order.status = 'Accepted'
            order.reach_day = reach_day
            order.admin_description = description
            flash('Order accepted!', 'success')
        elif action == 'decline':
            order.status = 'Declined'
            order.admin_description = description
            flash('Order declined.', 'warning')
            
        db.session.commit()
        return redirect(url_for('admin_orders'))
        
    return render_template('admin/manage_order.html', order=order)

def initialize_app():
    with app.app_context():
        db.create_all()
        # Create default admin if not exists
        admin = User.query.filter_by(email='admin@gmail.com').first()
        if not admin:
            hashed_pw = generate_password_hash('123', method='scrypt')
            admin_user = User(username='Admin', email='admin@gmail.com', password=hashed_pw, is_admin=True)
            db.session.add(admin_user)
            db.session.commit()

# Call initialization directly (works in Flask 2.3+)
initialize_app()

if __name__ == '__main__':
    app.run(debug=True)
