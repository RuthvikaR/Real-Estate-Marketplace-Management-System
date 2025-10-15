import matplotlib
import pandas as pd
import os
from flask import Flask, render_template, jsonify, request, redirect, url_for, session, flash, send_file
import folium
from folium.plugins import MarkerCluster
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, session
from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from datetime import datetime
from sqlalchemy import create_engine
import numpy as np
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from flask_mail import Mail, Message
from werkzeug.utils import secure_filename
from sqlalchemy.orm import joinedload
import math
import logging
from functools import wraps
from flask import session, redirect, url_for, flash
from datetime import datetime
import random
from collections import defaultdict
import matplotlib.pyplot as plt
matplotlib.use('Agg')  # Use a non-GUI backend
import seaborn as sns
from collections import Counter
from sqlalchemy import func







def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# Hardcoded admins
ADMINS = {
    "admin123@gmail.com": "password123"
}



app = Flask(__name__)
app.secret_key = 'your_secret_keyy'  # Change this to a strong secret in production
app.permanent_session_lifetime = timedelta(days=7)

UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')  # relative path       # make sure folder exists
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Make sure folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# PostgreSQL connection string
DATABASE_URL = "postgresql://postgres:#Imagine@localhost:5432/real_estate_db"
engine = create_engine(DATABASE_URL)

@app.route('/')
def index():
    return render_template('index.html')

# PostgreSQL config
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:#Imagine@localhost/real_estate_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    __tablename__ = 'userdata'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    role = db.Column(db.String(20), nullable=False)  # 'buyer', 'seller', or 'both'
    is_approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    buyer_profile = db.relationship("BuyerProfile", back_populates="user", uselist=False)
    seller_profile = db.relationship("SellerProfile", back_populates="user", uselist=False)


class BuyerProfile(db.Model):
    __tablename__ = 'buyer_profile'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('userdata.id'))
    budget = db.Column(db.Integer, nullable=True) 
    purpose = db.Column(db.String(50))  # Investment, Self-use, Rental
    location = db.Column(db.String(200))

    user = db.relationship("User", back_populates="buyer_profile")


class SellerProfile(db.Model):
    __tablename__ = 'seller_profile'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('userdata.id'))
    agency_name = db.Column(db.String(120))
    license_id = db.Column(db.String(50))
    property_types = db.Column(db.String(120))  # Residential, Commercial
    years_experience = db.Column(db.Integer)
    verification_documents = db.Column(db.String(200))
    location = db.Column(db.String(200))

    user = db.relationship("User", back_populates="seller_profile")

class Message(db.Model):
    __tablename__ = "messages"
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey("properties_dataset.property_id"), nullable=False)
    buyer_user_id = db.Column(db.Integer, db.ForeignKey("userdata.id"), nullable=False)
    seller_user_id = db.Column(db.Integer, db.ForeignKey("userdata.id"), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("userdata.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    property = db.relationship("Property", backref="messages")
    buyer = db.relationship("User", foreign_keys=[buyer_user_id], backref="messages_sent")
    seller = db.relationship("User", foreign_keys=[seller_user_id], backref="messages_received")

class Conversation(db.Model):
    __tablename__ = 'conversations'
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('properties_dataset.property_id'), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey('userdata.id'), nullable=False)
    seller_id = db.Column(db.Integer, db.ForeignKey('userdata.id'), nullable=False)
    last_message_time = db.Column(db.DateTime, default=datetime.utcnow)


# Lookup tables
class Ownership(db.Model):
    __tablename__ = 'ownership'
    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String)

class Age(db.Model):
    __tablename__ = 'age'
    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String)

class Furnish(db.Model):
    __tablename__ = 'furnish'
    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String)

class Amenities(db.Model):
    __tablename__ = 'amenities'
    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String)

class Property(db.Model):
    __tablename__ = 'properties_dataset'
    property_id = db.Column(db.Integer, primary_key=True)
    prop_name = db.Column(db.String, nullable=False)
    property_type = db.Column(db.String, nullable=False)
    city = db.Column("city", db.String)
    location = db.Column(db.String)
    bedroom_num = db.Column(db.Integer)
    bathroom_num = db.Column(db.Integer)
    balcony_num = db.Column(db.Integer)
    floor_num = db.Column(db.Integer)
    total_floor = db.Column(db.Integer)
    min_price_lakh = db.Column(db.Float)
    max_price_lakh = db.Column(db.Float)
    min_area_sqft = db.Column(db.Float)
    max_area_sqft = db.Column(db.Float)
    owntype = db.Column(db.Integer, db.ForeignKey('ownership.id'))
    age = db.Column(db.Integer, db.ForeignKey('age.id'))
    furnish = db.Column(db.Integer, db.ForeignKey('furnish.id'))
    amenities = db.Column(db.String)  # comma-separated amenity IDs
    secondary_tags = db.Column(db.String)  # comma-separated tags
    seller_user_id = db.Column(db.Integer, db.ForeignKey('userdata.id'), nullable=False)


    # Optional: relationships for easy label access
    ownership = db.relationship("Ownership", lazy='joined')
    property_age = db.relationship("Age", lazy='joined')
    property_furnish = db.relationship("Furnish", lazy='joined')
    property_amenities = db.relationship(
        "PropertyAmenities",
        back_populates="property",
        lazy='selectin'
    )

     # New columns
    seller_id = db.Column(db.Integer, nullable=True, default=lambda: random.randint(10000, 99999))
    approval_status = db.Column(db.String, nullable=False, default='Pending')  # default pending for new listings


    # Helper method to get amenity labels from comma-separated IDs
    def amenity_labels(self):
        if not self.amenities:
            return []
        ids = [int(x.strip()) for x in self.amenities.split(',')]
        amenities = Amenities.query.filter(Amenities.id.in_(ids)).all()
        amenity_dict = {a.id: a.label for a in amenities}
        return [amenity_dict[i] for i in ids if i in amenity_dict]
    
    # Helper to get secondary tags as a list
    def secondary_tags_list(self):
        if not self.secondary_tags:
            return []
        return [tag.strip() for tag in self.secondary_tags.split(',')]



class PropertyAmenities(db.Model):
    __tablename__ = 'property_amenities'
    property_id = db.Column(db.Integer, db.ForeignKey('properties_dataset.property_id'), primary_key=True)
    amenity_id = db.Column(db.Integer, db.ForeignKey('amenities.id'), primary_key=True)

    property = db.relationship("Property", back_populates="property_amenities")
    amenity = db.relationship("Amenities", lazy='joined')


class Favorite(db.Model):
    __tablename__ = "favorites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("userdata.id"), nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey("properties_dataset.property_id"), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    # ensure a buyer can't favorite the same property twice
    __table_args__ = (
        db.UniqueConstraint("user_id", "property_id", name="unique_user_property"),
    )

    # relationships for easier queries
    user = db.relationship("User", backref="favorites")
    property = db.relationship("Property", backref="favorited_by")


# Create tables
with app.app_context():
    db.create_all()


with app.app_context():
    # Fetch min and max values for price and area
    min_price = db.session.query(db.func.min(Property.min_price_lakh)).scalar()
    max_price = db.session.query(db.func.max(Property.max_price_lakh)).scalar()
    min_area = db.session.query(db.func.min(Property.min_area_sqft)).scalar()
    max_area = db.session.query(db.func.max(Property.max_area_sqft)).scalar()


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        remember = request.form.get('remember')  # Checkbox

        # --- Admin login ---
        if email in ADMINS and password == ADMINS[email]:
            session['user_role'] = 'admin'
            session['user_email'] = email
            session.permanent = True if remember else False
            flash('Logged in as admin.', 'success')
            return redirect(url_for('home'))

        # --- Regular user login (must exist in userdata table) ---
        user = User.query.filter_by(email=email).first()
        if user:
            if check_password_hash(user.password, password):
                if user.is_approved:
                    session['user_role'] = user.role
                    session['user_id'] = user.id
                    session['user_name'] = user.full_name
                    session.permanent = True if remember else False
                    flash(f'Welcome back, {user.full_name}!', 'success')
                    return redirect(url_for('home'))
                else:
                    flash('Your account is not approved yet.', 'warning')
            else:
                flash('Incorrect password.', 'error')
        else:
            flash('No account found with this email.', 'error')

    return render_template('login.html',user_name=session.get('user_name'),user_role=session.get('user_role'))



@app.route('/home')
def home():
    if 'user_role' not in session:
        return redirect(url_for('login'))
    return render_template('home.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        full_name = request.form['full_name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        selected_role = request.form.getlist("role")  # multiple role selection (checkboxes)

        # 1. Password check
        if password != confirm_password:
            flash('Passwords do not match. Please re-enter.', 'error')
            return redirect(url_for('signup'))

        # 2. Email check
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email is already registered. Please log in instead.', 'error')
            return redirect(url_for('login'))

        # 3. Create user
        hashed_password = generate_password_hash(password)
        new_user = User(
            email=email,
            password=hashed_password,
            full_name=full_name,
            role=",".join(selected_role) if selected_role else "buyer"  # fallback default
        )
        db.session.add(new_user)
        db.session.flush()  # Get new_user.id before commit

        # 4. Buyer profile
        if "buyer" in selected_role:
            buyer_profile = BuyerProfile(
                user_id=new_user.id,
                budget=int(request.form.get("budget_range", 0)),
                purpose=request.form.get("purpose"),
                location=request.form.get("buyer_location")
            )
            db.session.add(buyer_profile)

        # 5. Seller profile
        file = request.files.get("verification_documents")
        if file and file.filename.endswith(".pdf"):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            file_path = f"uploads/{filename}"   # ✅ always forward slashes
        else:
            file_path = "Not provided"

        if "seller" in selected_role:
            seller_profile = SellerProfile(
                user_id=new_user.id,
                agency_name=request.form.get("agency_name", "Not provided"),
                license_id=request.form.get("license_id", ""),
                property_types=request.form.get("property_types", "Residential"),
                years_experience=int(request.form.get("years_experience", 0)),
                verification_documents=file_path,  # store the path in DB,
                location=request.form.get("seller_location")
            )
            db.session.add(seller_profile)

        # 6. Commit all
        db.session.commit()

        flash('Signup successful! Await admin approval.', 'success')
        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/admin/user-approvals')
def user_approvals():
    if session.get('user_role') != 'admin':
        return redirect(url_for('login'))
    
    # Separate buyers and sellers
    buyers = User.query.filter(User.is_approved==False, User.role.like('%buyer%')).all()
    sellers = User.query.filter(User.is_approved==False, User.role.like('%seller%')).all()
    return render_template('user_approvals.html', buyers=buyers, sellers=sellers)


@app.route('/admin/view-buyer/<int:user_id>')
def view_buyer(user_id):
    if session.get('user_role') != 'admin':
        return redirect(url_for('login'))
    
    buyer = BuyerProfile.query.filter_by(user_id=user_id).first()
    user = User.query.get(user_id)
    if not buyer or not user:
        flash("Buyer not found.", "danger")
        return redirect(url_for('user_approvals'))
    
    return render_template('view_buyer.html', buyer=buyer, user=user)


@app.route('/admin/view-seller/<int:user_id>')
def view_seller(user_id):
    if session.get('user_role') != 'admin':
        return redirect(url_for('login'))
    
    seller = SellerProfile.query.filter_by(user_id=user_id).first()
    user = User.query.get(user_id)
    if not seller or not user:
        flash("Seller not found.", "danger")
        return redirect(url_for('user_approvals'))
    
    return render_template('view_seller.html', seller=seller, user=user)


# Approve a user (buyer or seller)
@app.route('/admin/approve-user/<int:user_id>', methods=['POST'])
def approve_user(user_id):
    if session.get('user_role') != 'admin':
        return redirect(url_for('login'))

    user = User.query.get(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for('user_approvals'))

    user.is_approved = True
    db.session.commit()
    flash(f"{user.full_name} has been approved.", "success")
    return redirect(url_for('user_approvals'))


# Reject a user (buyer or seller)
@app.route('/admin/reject-user/<int:user_id>', methods=['POST'])
def reject_user(user_id):
    if session.get('user_role') != 'admin':
        return redirect(url_for('login'))

    user = User.query.get(user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for('user_approvals'))

    # Optional: delete user or just mark rejected
    db.session.delete(user)
    db.session.commit()
    flash(f"{user.full_name} has been rejected and removed.", "warning")
    return redirect(url_for('user_approvals'))


# Configure logging
logging.basicConfig(level=logging.INFO)

@app.route("/property_listings")
def property_listings():
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 10))
    city = request.args.get("city")
    location = request.args.get("location")
    search_name = request.args.get("search_name")
    ownership_id = request.args.get("ownership")
    property_type = request.args.get("property_type")
    bathroom = request.args.get("bathroom")
    bedroom = request.args.get("bedroom")
    balcony = request.args.get("balcony")
    status = request.args.get("status")
    selected_amenities = request.args.getlist("amenities")
    selected_amenities = [a.strip() for a in selected_amenities if a.strip()]
    selected_age = request.args.get("age", "")
    min_price_filter = request.args.get("min_price", type=float)
    max_price_filter = request.args.get("max_price", type=float)
    min_area_filter = request.args.get("min_area", type=float)
    max_area_filter = request.args.get("max_area", type=float)

    # Get realistic min/max values for sliders
    min_price = db.session.query(db.func.min(Property.min_price_lakh))\
        .filter(Property.min_price_lakh > 0).scalar()
    max_price = db.session.query(db.func.max(Property.max_price_lakh))\
        .filter(Property.max_price_lakh < 1e6).scalar()

    min_area = db.session.query(db.func.min(Property.min_area_sqft))\
        .filter(Property.min_area_sqft > 50).scalar()
    max_area = db.session.query(db.func.max(Property.max_area_sqft)).scalar()


    # Pass these to the template so inputs keep their values
    applied_min_price = min_price_filter if min_price_filter is not None else min_price
    applied_max_price = max_price_filter if max_price_filter is not None else max_price
    applied_min_area = min_area_filter if min_area_filter is not None else min_area
    applied_max_area = max_area_filter if max_area_filter is not None else max_area



    offset = (page - 1) * limit

    query = Property.query.options(
        joinedload(Property.ownership),
        joinedload(Property.property_age),
        joinedload(Property.property_furnish)
    )
    
    # Only show approved properties
    query = query.filter(Property.approval_status == "Approved")

    # Apply filters
    if city:
        query = query.filter(Property.city == city)
    if location:
        query = query.filter(Property.location == location)
    if search_name:
        query = query.filter(Property.prop_name.ilike(f"%{search_name}%"))
    if ownership_id:
        query = query.filter(Property.owntype == int(ownership_id))
    if property_type:
        query = query.filter(Property.property_type == property_type)
    if bathroom:
        if bathroom.endswith('+'):
            query = query.filter(Property.bathroom_num >= float(bathroom[0]))
        else:
            query = query.filter(Property.bathroom_num == float(bathroom))
    if bedroom:
        if bedroom.endswith('+'):
            query = query.filter(Property.bedroom_num >= float(bedroom[0]))
        else:
            query = query.filter(Property.bedroom_num == float(bedroom))
    if balcony:
        if balcony.endswith('+'):
            query = query.filter(Property.balcony_num >= float(balcony[0]))
        else:
            query = query.filter(Property.balcony_num == float(balcony))
    if status:
        query = query.filter(Property.secondary_tags.ilike(f"%{status}%"))
    if selected_amenities:
        for a in selected_amenities:
            query = query.filter(Property.amenities.op('~')(f'(^|,){a}(,|$)'))
    if selected_age:
        query = query.filter(Property.age == int(selected_age))
    if min_price_filter is not None:
        query = query.filter(Property.min_price_lakh >= min_price_filter)
    if max_price_filter is not None:
        query = query.filter(Property.max_price_lakh <= max_price_filter)
    if min_area_filter is not None:
        query = query.filter(Property.min_area_sqft >= min_area_filter)
    if max_area_filter is not None:
        query = query.filter(Property.max_area_sqft <= max_area_filter)



    # Pagination
    total_properties = query.count()
    properties = (
        query.order_by(Property.property_id.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    total_pages = math.ceil(total_properties / limit)

    # Distinct cities and locations
    cities = [c[0] for c in db.session.query(Property.city).distinct().all()]
    locations = (
        [l[0] for l in db.session.query(Property.location).filter(Property.city == city).distinct().all()]
        if city else [l[0] for l in db.session.query(Property.location).distinct().all()]
    )

    # Lookup tables
    ownerships = db.session.query(Ownership).all()
    ages = db.session.query(Age).order_by(Age.id).all()
    amenities = db.session.query(Amenities).all()

    # Dynamic filters
    property_types = [p[0] for p in db.session.query(Property.property_type).distinct().all()]
    bathrooms = sorted({str(p[0]) for p in db.session.query(Property.bathroom_num).distinct().all()})
    bedrooms = sorted({str(p[0]) for p in db.session.query(Property.bedroom_num).distinct().all()})
    balconies = sorted({str(p[0]) for p in db.session.query(Property.balcony_num).distinct().all()})

    # Extract unique statuses
    all_tags = db.session.query(Property.secondary_tags).all()
    statuses = set()
    for tags in all_tags:
        if tags[0]:
            for tag in tags[0].split(','):
                cleaned = tag.strip()
                if cleaned:
                    statuses.add(cleaned)
    statuses = sorted(statuses)
 
    # In your Flask app, before render_template
    def valueToSlider(value, min_val, max_val, exponent=2):
        t = (value - min_val) / (max_val - min_val)
        return int((t ** (1/exponent)) * 1000)


    return render_template(
        "property_listings.html",
        properties=properties,
        page=page,
        total_pages=total_pages,
        limit=limit,
        cities=cities,
        locations=locations,
        ownerships=ownerships,
        property_types=property_types,
        bathrooms=bathrooms,
        bedrooms=bedrooms,
        balconies=balconies,
        statuses=statuses,
        amenities=amenities,
        ages=ages,
        selected_city=city,
        selected_location=location,
        selected_ownership=ownership_id,
        selected_property_type=property_type,
        selected_bathroom=bathroom,
        selected_bedroom=bedroom,
        selected_balcony=balcony,
        selected_status=status,
        selected_amenities=selected_amenities,
        selected_age=selected_age,
        search_name=search_name,
        min_price=min_price,
        max_price=max_price,
        min_area=min_area,
        max_area=max_area,
        applied_min_price=applied_min_price,
        applied_max_price=applied_max_price,
        applied_min_area=applied_min_area,
        applied_max_area=applied_max_area,
        valueToSlider=valueToSlider,
        user_name=session.get('user_name'),
        user_role=session.get('user_role')
    )

#----------------------------------------------------------------------------------------------
@app.route("/get_locations")
def get_locations():
    city = request.args.get("city")
    if city:
        locations = [l[0] for l in db.session.query(Property.location)
                     .filter(Property.city == city)
                     .distinct()
                     .all()]
    else:
        locations = [l[0] for l in db.session.query(Property.location).distinct().all()]
    return jsonify({"locations": locations})

@app.route("/property_search")
def property_search():
    city = request.args.get("city")
    location = request.args.get("location")
    q = request.args.get("q", "")  # typed text

    query = Property.query

    if city:
        query = query.filter(Property.city == city)
    if location:
        query = query.filter(Property.location == location)
    if q:
        query = query.filter(Property.prop_name.ilike(f"%{q}%"))

    results = [p.prop_name for p in query.limit(10).all()]  # limit results

    return jsonify(results)


#-----------------------------------------------------------------------------------------------


# Available datasets
DATASETS = {
    'Hyderabad': 'Datasets/Cleaned Datasets/Properties_Hyderabad.csv',
    'Kolkata': 'Datasets/Cleaned Datasets/Properties_Kolkata.csv',
    'Mumbai': 'Datasets/Cleaned Datasets/Properties_Mumbai.csv',
    'Gurgaon': 'Datasets/Cleaned Datasets/Properties_Gurgaon.csv'
}


@app.route('/select_city')
def select_city():
    cities = ['Hyderabad', 'Kolkata', 'Mumbai', 'Gurgaon']
    return render_template('select_city.html', cities=cities)


#----------Interactive Map Route----------
@app.route('/interactive_map/<city>')
def interactive_map(city):
    if city not in DATASETS:
        return "City not found", 404

    # Load and preprocess data
    df = pd.read_csv(DATASETS[city])
    df.columns = df.columns.str.strip()
    df['AVG_PRICE_LAKH'] = (df['MIN_PRICE_LAKH'] + df['MAX_PRICE_LAKH']) / 2
    df['AVG_AREA_SQFT'] = (df['MIN_AREA_SQFT'] + df['MAX_AREA_SQFT']) / 2
    df = df.dropna(subset=['LATITUDE', 'LONGITUDE', 'PROP_NAME', 'AVG_PRICE_LAKH', 'AVG_AREA_SQFT'])

    grouped = df.groupby('PROP_NAME').agg({
        'LATITUDE': 'mean',
        'LONGITUDE': 'mean',
        'AVG_PRICE_LAKH': 'mean',
        'AVG_AREA_SQFT': 'mean'
    }).reset_index()

    def get_marker_color(price_lakh):
        if price_lakh < 50:
            return 'green'
        elif price_lakh <= 100:
            return 'orange'
        else:
            return 'red'

    # Set map center
    city_centers = {
        'Gurgaon': [28.47844, 76.95611],
        'Mumbai': [19.113850, 72.916671],
        'Hyderabad': [17.385044, 78.486671],
        'Kolkata': [22.51389, 88.36680]
    }
    map_center = city_centers.get(city, [20.5937, 78.9629])

    map_object = folium.Map(location=map_center, zoom_start=12)
    marker_cluster = MarkerCluster().add_to(map_object)

    for _, row in grouped.iterrows():
        popup_text = (
            f"<b>{row['PROP_NAME']}</b><br>"
            f"Avg. Price: ₹{round(row['AVG_PRICE_LAKH'], 2)} lakh<br>"
            f"Avg. Area sqft: {round(row['AVG_AREA_SQFT'], 2)} sqft"
        )
        folium.Marker(
            location=[row['LATITUDE'], row['LONGITUDE']],
            tooltip=row['PROP_NAME'],
            popup=folium.Popup(popup_text, max_width=300),
            icon=folium.Icon(color=get_marker_color(row['AVG_PRICE_LAKH']))
        ).add_to(marker_cluster)

    map_html = map_object._repr_html_()

    return render_template("interactive_map.html", city=city, city_map=map_html)



# ------------------------Favorited Properties Route ---------------------------

@app.route("/toggle_favorite/<int:property_id>")
@login_required
def toggle_favorite(property_id):
    user_id = session.get("user_id")

    # check if already favorited
    existing = Favorite.query.filter_by(user_id=user_id, property_id=property_id).first()

    if existing:
        db.session.delete(existing)
        db.session.commit()
        flash("Removed from favorites.", "info")
    else:
        new_fav = Favorite(user_id=user_id, property_id=property_id)
        db.session.add(new_fav)
        db.session.commit()
        flash("Added to favorites!", "success")

    return redirect(url_for("property_listings"))

# Favorites page
@app.route("/favorited_properties")
@login_required
def favorited_properties():
    user_id = session.get("user_id")

    # get all favorites for this buyer
    favorites = Favorite.query.filter_by(user_id=user_id).all()
    properties = [f.property for f in favorites]  # get Property objects

    return render_template("favorited_properties.html", properties=properties)


@app.route("/interested_buyers", endpoint="interested_buyers")
@login_required
def interested_buyers():
    user_id = session.get("user_id")
    # Ensure the logged-in user is a seller
    role = session.get("user_role")
    if role != "seller":
        return "Access Denied", 403

    # Get all properties this seller has posted
    properties = Property.query.filter_by(seller_user_id=user_id).all()

    # Build a dictionary: {property: [list of buyers]}
    interested = {}
    for prop in properties:
        favorites = Favorite.query.filter_by(property_id=prop.property_id).all()
        buyers = [f.user for f in favorites]  # get User objects
        interested[prop] = buyers

    return render_template("interested_buyers.html", interested=interested)



# ------------------------------------------------------------------------------------


@app.route("/compare_properties")
def compare_properties():
    return render_template("compare_properties.html")


# API: Get full property details
@app.route("/api/property/<int:property_id>")
def property_api(property_id):
    prop = Property.query.get_or_404(property_id)

    # Preload all amenities to avoid multiple queries
    all_amenities = {a.id: a.label for a in Amenities.query.all()}

    def get_amenities(p):
        if not p.amenities:
            return []
        try:
            ids = [int(x.strip()) for x in p.amenities.split(',') if x.strip()]
        except ValueError:
            ids = []
        return [all_amenities[i] for i in ids if i in all_amenities]

    data = {
        "property_id": prop.property_id,
        "prop_name": prop.prop_name,
        "property_type": prop.property_type,
        "city": prop.city,
        "location": prop.location,
        "bedroom_num": prop.bedroom_num,
        "bathroom_num": prop.bathroom_num,
        "balcony_num": prop.balcony_num,
        "floor_num": prop.floor_num,
        "total_floor": prop.total_floor,
        "min_price_lakh": prop.min_price_lakh,
        "max_price_lakh": prop.max_price_lakh,
        "min_area_sqft": prop.min_area_sqft,
        "max_area_sqft": prop.max_area_sqft,
        "ownership": prop.ownership.label if prop.ownership else "-",
        "age": prop.property_age.label if prop.property_age else "-",
        "furnishing": prop.property_furnish.label if prop.property_furnish else "-",
        "amenities": get_amenities(prop),
        "secondary_tags": prop.secondary_tags_list()
    }

    return jsonify(data)


# API: Get property list for autocomplete
@app.route("/api/properties_list")
def properties_list():
    properties = Property.query.with_entities(
        Property.property_id, Property.prop_name, Property.city
    ).all()
    # Convert SQLAlchemy result to dict
    props_list = [{"id": p[0], "name": p[1], "city": p[2]} for p in properties]
    return jsonify(props_list)



@app.route("/manage_listings", methods=["GET", "POST"])
@login_required
def manage_listings():
    seller_user_id = session.get("user_id")  # logged-in user's ID

    ownerships = Ownership.query.all()
    ages = Age.query.all()
    furnishes = Furnish.query.all()
    amenities = Amenities.query.all()

    # Dynamic secondary tags from existing properties
    all_secondary_tags = Property.query.with_entities(Property.secondary_tags).all()
    secondary_tag_set = set()
    for tags_tuple in all_secondary_tags:
        tags_str = tags_tuple[0]
        if tags_str:
            for t in tags_str.split(','):
                secondary_tag_set.add(t.strip())
    secondary_tag_options = sorted(list(secondary_tag_set))

    # Dynamic options for auto-suggest fields
    property_types = [row[0] for row in db.session.query(Property.property_type).distinct().all()]
    cities = [row[0] for row in db.session.query(Property.city).distinct().all()]
    locations = [row[0] for row in db.session.query(Property.location).distinct().all()]

    if request.method == "POST":
        prop_name = request.form.get("prop_name")
        property_type = request.form.get("property_type")
        city = request.form.get("city")
        location = request.form.get("location")
        bedroom_num = request.form.get("bedroom_num")
        bathroom_num = request.form.get("bathroom_num")
        balcony_num = request.form.get("balcony_num")
        floor_num = request.form.get("floor_num")
        total_floor = request.form.get("total_floor")
        min_price = request.form.get("min_price_lakh")
        max_price = request.form.get("max_price_lakh")
        min_area = request.form.get("min_area_sqft")
        max_area = request.form.get("max_area_sqft")
        owntype = request.form.get("owntype")
        age = request.form.get("age")
        furnish = request.form.get("furnish")
        amenities_selected = request.form.getlist("amenities")
        secondary_tags_selected = request.form.getlist("secondary_tags")

        new_property = Property(
            prop_name=prop_name,
            property_type=property_type,
            city=city,
            location=location,
            bedroom_num=bedroom_num,
            bathroom_num=bathroom_num,
            balcony_num=balcony_num,
            floor_num=floor_num,
            total_floor=total_floor,
            min_price_lakh=min_price,
            max_price_lakh=max_price,
            min_area_sqft=min_area,
            max_area_sqft=max_area,
            owntype=owntype,
            age=age,
            furnish=furnish,
            amenities=",".join(amenities_selected),
            secondary_tags=",".join(secondary_tags_selected),
            seller_user_id=seller_user_id,  # IMPORTANT: link property to seller
            approval_status="Pending"
        )

        db.session.add(new_property)
        db.session.commit()
        flash("Your property has been submitted for approval.", "success")
        return redirect(url_for("manage_listings"))

    # Show only this seller’s properties
    properties = Property.query.filter_by(seller_user_id=seller_user_id).order_by(Property.property_id.desc()).all()

    return render_template(
        "manage_listings.html",
        ownerships=ownerships,
        ages=ages,
        furnishes=furnishes,
        amenities=amenities,
        properties=properties,
        secondary_tag_options=secondary_tag_options,
        property_types=property_types,
        cities=cities,
        locations=locations
    )

@app.route("/edit_listing_inline/<int:property_id>", methods=["POST"])
@login_required
def edit_listing_inline(property_id):
    seller_user_id = session.get("user_id")
    prop = Property.query.filter_by(property_id=property_id, seller_user_id=seller_user_id).first()
    if not prop:
        flash("Property not found or access denied.", "danger")
        return redirect(url_for("manage_listings"))

    prop.prop_name = request.form.get("prop_name")
    prop.property_type = request.form.get("property_type")
    prop.city = request.form.get("city")
    prop.location = request.form.get("location")
    prop.bedroom_num = request.form.get("bedroom_num")
    prop.bathroom_num = request.form.get("bathroom_num")
    prop.balcony_num = request.form.get("balcony_num")
    prop.floor_num = request.form.get("floor_num")
    prop.total_floor = request.form.get("total_floor")
    prop.min_price_lakh = request.form.get("min_price_lakh")
    prop.max_price_lakh = request.form.get("max_price_lakh")
    prop.min_area_sqft = request.form.get("min_area_sqft")
    prop.max_area_sqft = request.form.get("max_area_sqft")
    prop.owntype = request.form.get("owntype")
    prop.age = request.form.get("age")
    prop.furnish = request.form.get("furnish")
    prop.amenities = ",".join(request.form.getlist("amenities"))
    prop.secondary_tags = ",".join(request.form.getlist("secondary_tags"))

    db.session.commit()
    flash("Property updated successfully!", "success")
    return redirect(url_for("manage_listings"))


@app.route("/mark_sold/<int:property_id>", methods=["POST"])
@login_required
def mark_sold(property_id):
    prop = Property.query.filter_by(property_id=property_id).first()
    if not prop:
        return jsonify({"success": False, "message": "Property not found"}), 404

    prop.approval_status = "Sold"
    db.session.commit()

    # Return JSON response
    return jsonify({"success": True, "property_id": property_id})


@app.route("/property_approvals", methods=["GET", "POST"])
def property_approvals():
    # Fetch all properties that are pending approval
    pending_properties = Property.query.filter_by(approval_status="Pending").order_by(Property.property_id.desc()).all()

    if request.method == "POST":
        property_id = request.form.get("property_id")
        action = request.form.get("action")  # "approve" or "reject"

        prop = Property.query.get(property_id)
        if prop:
            if action == "approve":
                prop.approval_status = "Approved"
            elif action == "reject":
                prop.approval_status = "Rejected"

            db.session.commit()
            flash(f"Property '{prop.prop_name}' has been {prop.approval_status.lower()}.", "success")
        return redirect(url_for("property_approvals"))

    return render_template("property_approvals.html", properties=pending_properties)





# -----------------------------
# Helper: session-based login check
# -----------------------------
def login_required_session(func):
    def wrapper(*args, **kwargs):
        if not session.get('user_id'):
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper



# -----------------------------
# Helper: get or create conversation
# -----------------------------
def get_or_create_conversation(property_id, buyer_id, seller_id):
    conv = Conversation.query.filter_by(
        property_id=property_id, buyer_id=buyer_id, seller_id=seller_id
    ).first()
    if conv:
        return conv
    conv = Conversation(
        property_id=property_id,
        buyer_id=buyer_id,
        seller_id=seller_id,
        last_message_time=datetime.utcnow(),
    )
    db.session.add(conv)
    db.session.commit()
    return conv


# -----------------------------
# Start Chat (when buyer clicks “Message Seller”)
# -----------------------------
@app.route("/start_chat/<int:property_id>")
@login_required_session
def start_chat(property_id):
    user_id = session.get("user_id")
    role = session.get("role")

    prop = Property.query.filter_by(property_id=property_id).first_or_404()
    seller_id = prop.seller_user_id

    # Prevent seller from messaging themselves
    if role == "seller" and user_id == seller_id:
        flash("You cannot message yourself.")
        return redirect(url_for("seller_messages"))

    conv = get_or_create_conversation(property_id, buyer_id=user_id, seller_id=seller_id)
    return redirect(url_for("buyer_messages", conversation_id=conv.id))

# -----------------------------
# Buyer messages page
# -----------------------------
@app.route("/buyer_messages")
@login_required_session
def buyer_messages():
    print("SESSION DATA:", dict(session))
    role = (session.get("user_role") or "").lower()
    if role != "buyer":
        return "Access Denied", 403
    conversation_id = request.args.get("conversation_id", type=int)
    return render_template(
        "buyer_messages.html",
        open_conversation_id=conversation_id,
        user_id=session.get("user_id"),
        full_name=session.get("full_name"),
    )

# -----------------------------
# Seller messages page
# -----------------------------
@app.route("/seller_messages")
@login_required_session
def seller_messages():
    role = (session.get("user_role") or "").lower()
    if role != "seller":
        return "Access Denied", 403
    conversation_id = request.args.get("conversation_id", type=int)
    return render_template(
        "seller_messages.html",
        open_conversation_id=conversation_id,
        user_id=session.get("user_id"),
        full_name=session.get("full_name"),
    )

# -----------------------------
# API: Get all conversations for current user
# -----------------------------
@app.route("/api/conversations")
@login_required_session
def api_conversations():
    user_id = session.get("user_id")

    as_buyer = Conversation.query.filter_by(buyer_id=user_id).all()
    as_seller = Conversation.query.filter_by(seller_id=user_id).all()
    convs = as_buyer + as_seller

    result = []
    for c in convs:
        prop = Property.query.get(c.property_id)
        other_user_id = c.seller_id if c.buyer_id == user_id else c.buyer_id
        other_user = User.query.get(other_user_id)
        last_msg = (
            Message.query.filter_by(
                property_id=c.property_id,
                buyer_user_id=c.buyer_id,
                seller_user_id=c.seller_id,
            )
            .order_by(Message.timestamp.desc())
            .first()
        )
        preview = last_msg.message[:100] + "..." if last_msg else ""
        result.append(
            {
                "conversation_id": c.id,
                "property_name": prop.prop_name if prop else "",
                "other_user_name": other_user.full_name if other_user else "Unknown",
                "last_message_time": c.last_message_time.isoformat()
                if c.last_message_time
                else None,
                "preview": preview,
            }
        )
    result.sort(key=lambda x: x["last_message_time"] or "", reverse=True)
    return jsonify(result)


# -----------------------------
# API: Get all messages for a conversation
# -----------------------------
@app.route("/api/messages/<int:conversation_id>")
@login_required_session
def api_messages(conversation_id):
    user_id = session.get("user_id")
    conv = Conversation.query.get_or_404(conversation_id)

    if user_id not in (conv.buyer_id, conv.seller_id):
        return "Forbidden", 403

    msgs = (
        Message.query.filter_by(
            property_id=conv.property_id,
            buyer_user_id=conv.buyer_id,
            seller_user_id=conv.seller_id,
        )
        .order_by(Message.timestamp.asc())
        .all()
    )

    data = [
        {
            "id": m.id,
            "sender_id": m.sender_id,
            "message": m.message,
            "timestamp": m.timestamp.isoformat(),
        }
        for m in msgs
    ]

    return jsonify({"messages": data, "current_user_id": user_id})


# -----------------------------
# API: Send new message
# -----------------------------
@app.route("/api/send_message", methods=["POST"])
@login_required_session
def api_send_message():

    data = request.get_json()
    conversation_id = data.get("conversation_id")
    message_text = data.get("message", "").strip()
    user_id = session.get("user_id")

    if not message_text:
        return jsonify({"error": "Message cannot be empty"}), 400

    conv = Conversation.query.get_or_404(conversation_id)
    if user_id not in (conv.buyer_id, conv.seller_id):
        return "Forbidden", 403

    msg = Message(
        property_id=conv.property_id,
        buyer_user_id=conv.buyer_id,
        seller_user_id=conv.seller_id,
        sender_id=user_id,
        message=message_text,
        timestamp=datetime.utcnow(),
    )
    db.session.add(msg)
    conv.last_message_time = datetime.utcnow()
    db.session.commit()

    return jsonify({"success": True, "timestamp": msg.timestamp.isoformat()})



@app.route('/select_analytics')
def select_analytics():

    return render_template('select_analytics.html')




sns.set(style="whitegrid")

# Make sure these folders exist
os.makedirs("static/analytics/users", exist_ok=True)
os.makedirs("static/analytics/properties", exist_ok=True)

# ----------------- USER ANALYTICS -----------------
@app.route("/admin/user_analytics")
def user_analytics():
    img_folder = "static/analytics/users"

    # --- Users by role ---
    users_by_role = db.session.query(User.role, func.count(User.id)).group_by(User.role).all()
    roles, counts = zip(*users_by_role) if users_by_role else ([], [])
    plt.figure(figsize=(6,4))
    sns.barplot(x=list(roles), y=list(counts), palette="pastel")
    plt.title("Users by Role")
    plt.ylabel("Count")
    plt.savefig(os.path.join(img_folder, "users_by_role.png"))
    plt.close()

    # --- Approved vs Unapproved ---
    approved_counts = db.session.query(User.is_approved, func.count(User.id)).group_by(User.is_approved).all()
    labels = ["Approved" if x[0] else "Unapproved" for x in approved_counts]
    values = [x[1] for x in approved_counts]
    plt.figure(figsize=(5,5))
    plt.pie(values, labels=labels, autopct='%1.1f%%', colors=["#4CAF50","#FF5722"])
    plt.title("Approved vs Unapproved Users")
    plt.savefig(os.path.join(img_folder, "approved_vs_unapproved.png"))
    plt.close()

    # --- Buyers per city ---
    buyers_per_city = db.session.query(BuyerProfile.location, func.count(BuyerProfile.id))\
        .group_by(BuyerProfile.location).all()
    if buyers_per_city:
        cities, counts = zip(*buyers_per_city)
        plt.figure(figsize=(8,5))
        sns.barplot(x=list(cities), y=list(counts), palette="Blues_d")
        plt.xticks(rotation=0)
        plt.title("Buyers per City")
        plt.savefig(os.path.join(img_folder, "buyers_per_city.png"))
        plt.close()

    # --- Top buyers (messages sent) ---
    top_buyers_messages = db.session.query(User.full_name, func.count(Message.id))\
        .join(Message, Message.buyer_user_id==User.id)\
        .group_by(User.id).order_by(func.count(Message.id).desc()).limit(10).all()
    if top_buyers_messages:
        names, counts = zip(*top_buyers_messages)
        plt.figure(figsize=(8,5))
        sns.barplot(x=list(names), y=list(counts), palette="Greens_d")
        plt.xticks(rotation=0)
        plt.title("Top 10 Buyers")
        plt.savefig(os.path.join(img_folder, "top_buyers_messages.png"))
        plt.close()

    # --- Top sellers (properties listed) ---
    top_sellers_properties = db.session.query(User.full_name, func.count(Property.property_id))\
        .join(Property, Property.seller_user_id==User.id)\
        .group_by(User.id).order_by(func.count(Property.property_id).desc()).limit(10).all()
    if top_sellers_properties:
        names, counts = zip(*top_sellers_properties)
        plt.figure(figsize=(8,5))
        sns.barplot(x=list(names), y=list(counts), palette="Purples_d")
        plt.xticks(rotation=0)
        plt.title("Top 10 Sellers")
        plt.savefig(os.path.join(img_folder, "top_sellers_properties.png"))
        plt.close()

    # --- Percentage of buyers with completed profile ---
    total_buyers = User.query.filter(User.role.in_(["buyer","both"])).count()
    complete_buyers = BuyerProfile.query.filter(
        BuyerProfile.budget.isnot(None),
        BuyerProfile.purpose.isnot(None),
        BuyerProfile.location.isnot(None)
    ).count()
    complete_percentage = round((complete_buyers/total_buyers)*100, 2) if total_buyers else 0

    return render_template("user_analytics.html", complete_percentage=complete_percentage)





# ----------------- PROPERTY ANALYTICS -----------------
@app.route("/admin/property_analytics")
def property_analytics():
    img_folder = "static/analytics/properties"

    # Total properties by city
    properties_by_city = db.session.query(Property.city, func.count(Property.property_id))\
        .group_by(Property.city).all()
    if properties_by_city:
        cities, counts = zip(*properties_by_city)
        plt.figure(figsize=(12,8))
        sns.barplot(x=list(cities), y=list(counts), palette="Oranges_d")
        plt.xticks(rotation=25)
        plt.title("Properties by City")
        plt.savefig(os.path.join(img_folder, "properties_by_city.png"))
        plt.close()

    # Properties by type
    properties_by_type = db.session.query(Property.property_type, func.count(Property.property_id))\
        .group_by(Property.property_type).all()
    if properties_by_type:
        types, counts = zip(*properties_by_type)
        plt.figure(figsize=(10,6))
        sns.barplot(x=list(types), y=list(counts), palette="Set2")
        plt.xticks(rotation=35)
        plt.title("Properties by Type")
        plt.savefig(os.path.join(img_folder, "properties_by_type.png"))
        plt.close()

    # Properties approval status
    approval_counts = db.session.query(Property.approval_status, func.count(Property.property_id))\
        .group_by(Property.approval_status).all()
    if approval_counts:
        labels, values = zip(*approval_counts)
        plt.figure(figsize=(6,5))
        plt.pie(values, labels=labels, autopct='%1.1f%%', colors=sns.color_palette("pastel"))
        plt.title("Properties Approval Status")
        plt.savefig(os.path.join(img_folder, "approval_status.png"))
        plt.close()






    prices = [p.min_price_lakh for p in Property.query.all() if p.min_price_lakh]

    if prices:
        prices = np.array(prices)
        lower = np.percentile(prices, 10)
        upper = np.percentile(prices, 99)
        filtered_prices = prices[(prices >= lower) & (prices <= upper)]

        plt.figure(figsize=(8,5))
        sns.histplot(filtered_prices, bins=20, kde=True, color="skyblue")
        plt.title("Property Price Distribution (Lakh INR)")
        plt.xlabel("Price (Lakh)")
        plt.ylabel("Number of Properties")
        plt.savefig(os.path.join(img_folder, "price_distribution.png"))
        plt.close()


    # Most common amenities
    all_amenities = []
    for p in Property.query.all():
        all_amenities.extend(p.amenity_labels())
    amenity_counts = Counter(all_amenities).most_common(10)
    if amenity_counts:
        labels, values = zip(*amenity_counts)
        plt.figure(figsize=(12,8))
        sns.barplot(x=list(labels), y=list(values), palette="viridis")
        plt.xticks(rotation=35)
        plt.title("Top 10 Most Common Amenities")
        plt.savefig(os.path.join(img_folder, "top_amenities.png"))
        plt.close()

    return render_template("property_analytics.html")





# ================================
# PROFILE ROUTES
# ================================

@app.route("/profile")
@login_required
def profile_redirect():
    """Redirect user to their role-based profile"""
    role = session.get("user_role")
    if role == "admin":
        return redirect(url_for("admin_profile"))
    elif role == "seller":
        return redirect(url_for("seller_profile"))
    else:
        return redirect(url_for("buyer_profile"))


@app.route("/profile/admin")
@login_required
def admin_profile():
    if session.get("user_role") != "admin":
        return "Access Denied", 403
    user = User.query.get(session.get("user_id"))
    return render_template("admin_profile.html", user=user)


@app.route("/profile/seller")
@login_required
def seller_profile():
    if session.get("user_role") != "seller":
        return "Access Denied", 403
    user = User.query.get(session.get("user_id"))
    profile = user.seller_profile
    properties = Property.query.filter_by(seller_user_id=user.id).all()
    return render_template("seller_profile.html", user=user, profile=profile, properties=properties)


@app.route("/profile/buyer")
@login_required
def buyer_profile():
    if session.get("user_role") != "buyer":
        return "Access Denied", 403
    user = User.query.get(session.get("user_id"))
    profile = user.buyer_profile
    favorites = Favorite.query.filter_by(user_id=user.id).all()
    return render_template("buyer_profile.html", user=user, profile=profile, favorites=favorites)


from flask import request, flash, redirect, render_template, url_for, session
from werkzeug.security import generate_password_hash

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    """General settings page — role-based view and profile update"""
    user_id = session.get("user_id")
    user = User.query.get(user_id)

    if request.method == "POST":
        # Get updated data
        full_name = request.form.get("full_name")
        phone = request.form.get("phone")
        new_password = request.form.get("password")

        # Update fields
        if full_name:
            user.full_name = full_name
        if phone:
            user.phone = phone
        if new_password:
            user.password = generate_password_hash(new_password)

        db.session.commit()
        flash("Profile updated successfully!", "success")

        # Redirect back to role-specific profile
        role = session.get("user_role")
        if role == "admin":
            return redirect(url_for("admin_profile"))
        elif role == "seller":
            return redirect(url_for("seller_profile"))
        else:
            return redirect(url_for("buyer_profile"))

    # Render role-specific settings
    role = session.get("user_role")
    if role == "admin":
        return render_template("settings_admin.html", user=user)
    elif role == "seller":
        return render_template("settings_seller.html", user=user)
    else:
        return render_template("settings_buyer.html", user=user)


if __name__ == '__main__':
    app.run(debug=True)