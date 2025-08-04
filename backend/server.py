from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
import io
from reportlab.lib.pagesizes import letter, A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.colors import black, grey
from reportlab.lib import colors
from fastapi.responses import Response

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
SECRET_KEY = "your-secret-key-here-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/token")

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: str
    role: str = "user"  # admin or user
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

class UserCreate(BaseModel):
    username: str
    email: str
    password: str
    role: str = "user"

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class Buyer(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    company: str
    phone: str
    address: str
    gst: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class BuyerCreate(BaseModel):
    name: str
    company: str
    phone: str
    address: str
    gst: Optional[str] = None

class Order(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    order_no: int
    type: str  # "box" or "pad"
    buyer_id: str
    buyer_name: str
    order_date: datetime
    delivery_date: datetime
    dimensions: Dict[str, float]  # {"length": 10, "breadth": 8, "height": 6} or {"length": 10, "breadth": 8}
    ply: int  # 3 or 5
    gsm_values: List[int]  # array of GSM values based on ply
    quality: List[str]  # quality for each layer
    quantity: int
    rate: float
    print_type: str = "none"  # none, 1-side, 2-side, 4-side
    addons: List[str] = []  # pin, patti, handle, partition
    wastage_percent: float = 0
    remarks: Optional[str] = None
    is_billed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

class OrderCreate(BaseModel):
    type: str
    buyer_id: str
    order_date: datetime
    delivery_date: datetime
    dimensions: Dict[str, float]
    ply: int
    gsm_values: List[int]
    quality: List[str]
    quantity: int
    rate: Optional[float] = None
    print_type: str = "none"
    addons: List[str] = []
    wastage_percent: float = 0
    remarks: Optional[str] = None

class Bill(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    bill_no: int
    order_id: str
    order_no: int
    tax_percent: float = 0
    discount: float = 0
    transport: float = 0
    total_amount: float
    created_at: datetime = Field(default_factory=datetime.utcnow)

class BillCreate(BaseModel):
    order_id: str
    tax_percent: float = 0
    discount: float = 0
    transport: float = 0

# Security functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"username": username})
    if user is None:
        raise credentials_exception
    return User(**user)

# Rate calculation functions
def calculate_surface_area(dimensions: Dict[str, float], order_type: str) -> float:
    """Calculate surface area based on order type"""
    if order_type == "box":
        l, b, h = dimensions["length"], dimensions["breadth"], dimensions["height"]
        return 2 * (l*b + b*h + h*l)
    else:  # pad
        return dimensions["length"] * dimensions["breadth"]

def calculate_auto_rate(dimensions: Dict[str, float], order_type: str, gsm_values: List[int], 
                       print_type: str, addons: List[str], wastage_percent: float) -> float:
    """Auto calculate rate based on parameters"""
    
    # Sample rates - in production these would come from settings
    PAPER_RATE_PER_GSM = 0.05  # per sq.unit per GSM
    PRINT_RATES = {
        "none": 0,
        "1-side": 2,
        "2-side": 4,
        "4-side": 8
    }
    ADDON_RATES = {
        "pin": 1,
        "patti": 2,
        "handle": 3,
        "partition": 5
    }
    
    # Calculate surface area
    surface_area = calculate_surface_area(dimensions, order_type)
    
    # Calculate paper cost (Surface Area × GSM × Paper rate)
    total_gsm = sum(gsm_values)
    paper_cost = surface_area * total_gsm * PAPER_RATE_PER_GSM
    
    # Add print cost
    print_cost = PRINT_RATES.get(print_type, 0)
    
    # Add addon costs
    addon_cost = sum(ADDON_RATES.get(addon, 0) for addon in addons)
    
    # Base cost
    base_cost = paper_cost + print_cost + addon_cost
    
    # Add wastage
    total_cost = base_cost * (1 + wastage_percent / 100)
    
    return round(total_cost, 2)

# Authentication routes
@api_router.post("/register", response_model=User)
async def register(user: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"username": user.username})
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    
    # Hash password and create user
    hashed_password = get_password_hash(user.password)
    user_dict = user.dict()
    user_dict["password"] = hashed_password
    user_obj = User(**{k: v for k, v in user_dict.items() if k != "password"})
    
    await db.users.insert_one({**user_obj.dict(), "password": hashed_password})
    return user_obj

@api_router.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    user = await db.users.find_one({"username": form_data.username})
    if not user or not verify_password(form_data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user["username"]}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@api_router.get("/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

# Buyer routes
@api_router.post("/buyers", response_model=Buyer)
async def create_buyer(buyer: BuyerCreate, current_user: User = Depends(get_current_user)):
    buyer_obj = Buyer(**buyer.dict())
    await db.buyers.insert_one(buyer_obj.dict())
    return buyer_obj

@api_router.get("/buyers", response_model=List[Buyer])
async def get_buyers(current_user: User = Depends(get_current_user)):
    buyers = await db.buyers.find().to_list(1000)
    return [Buyer(**buyer) for buyer in buyers]

@api_router.put("/buyers/{buyer_id}", response_model=Buyer)
async def update_buyer(buyer_id: str, buyer: BuyerCreate, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    result = await db.buyers.update_one({"id": buyer_id}, {"$set": buyer.dict()})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Buyer not found")
    
    updated_buyer = await db.buyers.find_one({"id": buyer_id})
    return Buyer(**updated_buyer)

@api_router.delete("/buyers/{buyer_id}")
async def delete_buyer(buyer_id: str, current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    result = await db.buyers.delete_one({"id": buyer_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Buyer not found")
    return {"message": "Buyer deleted successfully"}

# Order routes
@api_router.post("/orders", response_model=Order)
async def create_order(order: OrderCreate, current_user: User = Depends(get_current_user)):
    # Get buyer info
    buyer = await db.buyers.find_one({"id": order.buyer_id})
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer not found")
    
    # Get next order number
    last_order = await db.orders.find_one(sort=[("order_no", -1)])
    next_order_no = (last_order["order_no"] + 1) if last_order else 1
    
    # Calculate auto rate if not provided
    if order.rate is None:
        order.rate = calculate_auto_rate(
            order.dimensions, order.type, order.gsm_values,
            order.print_type, order.addons, order.wastage_percent
        )
    
    order_dict = order.dict()
    order_dict.update({
        "order_no": next_order_no,
        "buyer_name": buyer["name"]
    })
    
    order_obj = Order(**order_dict)
    await db.orders.insert_one(order_obj.dict())
    return order_obj

@api_router.get("/orders", response_model=List[Order])
async def get_orders(
    buyer_id: Optional[str] = None,
    ply: Optional[int] = None,
    print_type: Optional[str] = None,
    sort_by: str = "order_date",
    current_user: User = Depends(get_current_user)
):
    # Build filter
    filter_dict = {}
    if buyer_id:
        filter_dict["buyer_id"] = buyer_id
    if ply:
        filter_dict["ply"] = ply
    if print_type:
        filter_dict["print_type"] = print_type
    
    # If user is not admin, only show their orders (this assumes orders have user_id)
    if current_user.role != "admin":
        filter_dict["created_by"] = current_user.id
    
    # Sort mapping
    sort_field = {
        "order_date": "order_date",
        "delivery_date": "delivery_date",
        "order_no": "order_no"
    }.get(sort_by, "order_date")
    
    orders = await db.orders.find(filter_dict).sort(sort_field, -1).to_list(1000)
    return [Order(**order) for order in orders]

@api_router.get("/orders/{order_id}", response_model=Order)
async def get_order(order_id: str, current_user: User = Depends(get_current_user)):
    order = await db.orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return Order(**order)

@api_router.put("/orders/{order_id}", response_model=Order)
async def update_order(order_id: str, order: OrderCreate, current_user: User = Depends(get_current_user)):
    # Check if order exists and is not billed
    existing_order = await db.orders.find_one({"id": order_id})
    if not existing_order:
        raise HTTPException(status_code=404, detail="Order not found")
    if existing_order["is_billed"]:
        raise HTTPException(status_code=400, detail="Cannot edit billed order")
    
    # Get buyer info
    buyer = await db.buyers.find_one({"id": order.buyer_id})
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer not found")
    
    # Recalculate rate
    if order.rate is None:
        order.rate = calculate_auto_rate(
            order.dimensions, order.type, order.gsm_values,
            order.print_type, order.addons, order.wastage_percent
        )
    
    order_dict = order.dict()
    order_dict["buyer_name"] = buyer["name"]
    
    result = await db.orders.update_one({"id": order_id}, {"$set": order_dict})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Order not found")
    
    updated_order = await db.orders.find_one({"id": order_id})
    return Order(**updated_order)

# Billing routes
@api_router.post("/bills", response_model=Bill)
async def create_bill(bill: BillCreate, current_user: User = Depends(get_current_user)):
    # Get order
    order = await db.orders.find_one({"id": bill.order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Get next bill number
    last_bill = await db.bills.find_one(sort=[("bill_no", -1)])
    next_bill_no = (last_bill["bill_no"] + 1) if last_bill else 1
    
    # Calculate total amount
    base_amount = order["rate"] * order["quantity"]
    tax_amount = base_amount * bill.tax_percent / 100
    total_amount = base_amount + tax_amount - bill.discount + bill.transport
    
    bill_dict = bill.dict()
    bill_dict.update({
        "bill_no": next_bill_no,
        "order_no": order["order_no"],
        "total_amount": total_amount
    })
    
    bill_obj = Bill(**bill_dict)
    await db.bills.insert_one(bill_obj.dict())
    
    # Mark order as billed
    await db.orders.update_one({"id": bill.order_id}, {"$set": {"is_billed": True}})
    
    return bill_obj

@api_router.get("/bills", response_model=List[Bill])
async def get_bills(current_user: User = Depends(get_current_user)):
    bills = await db.bills.find().to_list(1000)
    return [Bill(**bill) for bill in bills]

# PDF Generation
def create_production_order_pdf(order: dict, buyer: dict) -> bytes:
    """Generate Production Order PDF"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph("PRODUCTION ORDER", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))
    
    # Order details table
    order_data = [
        ['Order No:', str(order['order_no'])],
        ['Order Date:', order['order_date'].strftime('%Y-%m-%d')],
        ['Delivery Date:', order['delivery_date'].strftime('%Y-%m-%d')],
        ['Type:', order['type'].upper()],
        ['Buyer:', buyer['name']],
        ['Company:', buyer['company']],
        ['Quantity:', str(order['quantity'])],
        ['Ply:', str(order['ply'])],
        ['GSM Values:', ', '.join(map(str, order['gsm_values']))],
        ['Quality:', ', '.join(order['quality'])],
        ['Print Type:', order['print_type']],
        ['Add-ons:', ', '.join(order['addons']) if order['addons'] else 'None'],
        ['Wastage %:', f"{order['wastage_percent']}%"],
        ['Rate per unit:', f"₹{order['rate']}"],
        ['Total Amount:', f"₹{order['rate'] * order['quantity']}"]
    ]
    
    if order['type'] == 'box':
        dimensions = f"L:{order['dimensions']['length']} × B:{order['dimensions']['breadth']} × H:{order['dimensions']['height']}"
    else:
        dimensions = f"L:{order['dimensions']['length']} × B:{order['dimensions']['breadth']}"
    
    order_data.insert(4, ['Dimensions:', dimensions])
    
    table = Table(order_data, colWidths=[2*inch, 4*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(table)
    
    if order.get('remarks'):
        story.append(Spacer(1, 12))
        story.append(Paragraph(f"<b>Remarks:</b> {order['remarks']}", styles['Normal']))
    
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

@api_router.get("/orders/{order_id}/production-order-pdf")
async def get_production_order_pdf(order_id: str, current_user: User = Depends(get_current_user)):
    order = await db.orders.find_one({"id": order_id})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    buyer = await db.buyers.find_one({"id": order["buyer_id"]})
    if not buyer:
        raise HTTPException(status_code=404, detail="Buyer not found")
    
    pdf_content = create_production_order_pdf(order, buyer)
    
    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=production_order_{order['order_no']}.pdf"}
    )

class RateCalculationRequest(BaseModel):
    dimensions: Dict[str, float]
    order_type: str
    gsm_values: List[int]
    print_type: str = "none"
    addons: List[str] = []
    wastage_percent: float = 0

# Calculate rate endpoint
@api_router.post("/calculate-rate")
async def calculate_rate(
    request: RateCalculationRequest,
    current_user: User = Depends(get_current_user)
):
    rate = calculate_auto_rate(
        request.dimensions, request.order_type, request.gsm_values,
        request.print_type, request.addons, request.wastage_percent
    )
    return {"rate": rate}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()