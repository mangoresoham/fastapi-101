from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from models import Products
from config import session, engine
import db_models
from sqlalchemy.orm import Session

app = FastAPI()

app.add_middleware(
    CORSMiddleware, 
    allow_origins = ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# migrate db
db_models.Base.metadata.create_all(bind = engine)

@app.get("/")
def greet():
    return "hello"

products = [
    Products(id=1,name= "Laptop",description= "Gaming Laptop", price = 120000, quantity = 12),
    Products(id=2,name= "Phone",description= "Mid Range Laptop", price = 12000, quantity = 100),
    Products(id=3,name= "Headphones",description= "ANC Headphones", price = 19000, quantity = 20),
    Products(id=4,name= "Mouse",description= "Gaming Mouse", price = 20000, quantity = 30)
]

def get_db():
    db = session()
    try:
        yield db
    finally:
        db.close()

def init_db():
    db = session()

    count = db.query(db_models.Products).count()
    print("Count :", count)

    if count == 0 :
        for product in products :
            db.add(db_models.Products(**product.model_dump()))
            db.commit()
    else:
        print("Data Already Inserted")

init_db()

@app.get("/products/")
def get_all_products(db:Session = Depends(get_db)):
    db_products = db.query(db_models.Products).all()
    return db_products

@app.get("/products/{id}")
def get_product_by_id(id : int,db:Session = Depends(get_db)):
        db_product = db.query(db_models.Products).filter(db_models.Products.id == id).first() 
        if db_product:  
            return db_product
        raise HTTPException(
            status_code=404,
            detail="Product Not Found"
        )


@app.post("/products/")
def add_product(product : Products, db:Session = Depends(get_db)):
    # products.append(product)
    db_product = db_models.Products(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return product

@app.put("/products/{id}")
def update_product(id: int, product: Products, db: Session = Depends(get_db)):
    # Fetch the existing row from the database.
    # SQLAlchemy returns a Product object that is attached to the current session
    # (i.e., SQLAlchemy is tracking any changes made to it).
    db_product = db.query(db_models.Products).filter(db_models.Products.id == id).first()

    if not db_product:
        raise HTTPException(
            status_code=404,
            detail="Product Not Found"
        )

    # 'product' is a Pydantic model containing the request data.
    # Convert it to a dictionary and copy each field onto the tracked
    # SQLAlchemy object. SQLAlchemy detects these changes automatically.
    for key, value in product.model_dump().items():
        setattr(db_product, key, value)

    # Persist the changes to the database.
    db.commit()

    # Reload the object from the database so it reflects the latest state.
    db.refresh(db_product)

    return db_product


@app.delete("/products/{id}")
def delete_product(id: int, db: Session = Depends(get_db)):
    # Fetch the row to delete. The returned object is already tracked
    # by SQLAlchemy, so it can be passed directly to db.delete().
    db_product = db.query(db_models.Products).filter(db_models.Products.id == id).first()

    if not db_product:
        raise HTTPException(
            status_code=404,
            detail="Product Not Found"
        )


    # Mark the tracked object for deletion.
    db.delete(db_product)

    # Execute the DELETE statement in the database.
    db.commit()

    return {
        "message": "Product Deleted",
        "id": id
    }