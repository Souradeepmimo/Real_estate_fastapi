from fastapi import APIRouter,Depends,status,Response,HTTPException
from real_estate import database,schemas,models,hashing
from sqlalchemy.orm import Session
from typing import List
from real_estate.router import oauth2
from real_estate.redis_client import redis_client
from real_estate.task.email_utils import  send_email
from real_estate.task.sms_utils import send_sms
import json
from fastapi.encoders import jsonable_encoder

router = APIRouter(tags=['Property'])
get_db = database.get_db

@router.post("/filterproperties",status_code=200, response_model=List[schemas.PropertyOut])
def filter_properties(filters:dict,db:Session=Depends(get_db)):
    query = db.query(models.Property)

    if 'location' in filters:
       query = query.filter(models.Property.location.ilike(f"%{filters['location']}%"))

    if 'max_price' in filters:
        query = query.filter(models.Property.price<=filters['max_price'])

    if 'property_type' in filters:
        query = query.filter(models.Property.property_type.ilike(f"%{filters['property_type']}%"))

    print("Running query now...")
    result = query.all()
    print("Query result:", result)

    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="no properties found")

    return jsonable_encoder(result)

@router.get("/getproperties/",status_code=200,response_model=List[schemas.ShowProperty])
def getproperties(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    properties = db.query(models.Property).all()

    if not properties:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="no properties found")

    cache_property = redis_client.get('all_properties')

    if cache_property:
        print("serving cache from property 2")
        return json.loads(cache_property)

    property_list = [schemas.ShowProperty.from_orm(property).model_dump() for property in properties]
    redis_client.setex("all_properties",60,json.dumps(jsonable_encoder(property_list)))

    return properties

@router.get("/getpropertybyid/{id}",status_code=200,response_model=schemas.ShowProperty)
def getpropertybyid(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    property = db.query(models.Property).filter(models.Property.id==id).first()

    if not property:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"property with id {id} not found")

    cache_key = f"property_{id}"
    cache_property = redis_client.get(cache_key)
    if cache_property:
        print("serving property from redis cache")
        return json.loads(cache_property)

    property_redis = schemas.ShowProperty.from_orm(property).model_dump()
    redis_client.setex(cache_key,60,json.dumps(jsonable_encoder(property_redis)))

    return property_redis

@router.post("/postproperty",status_code=status.HTTP_201_CREATED,response_model=schemas.ShowProperty)
def postproperty(request:schemas.Property,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['admin','agent','owner'] :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="unauthorised access")

    existing_property = db.query(models.Property).filter(models.Property.location==request.location,
    models.Property.title==request.title).first()

    if existing_property:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='property with same title and location already exist')

    new_property = models.Property(title=request.title,description=request.description,
    price=request.price,location=request.location,listed_by=current_user.id,is_available=request.is_available,
    property_type=request.property_type)

    db.add(new_property)
    db.commit()

    return new_property

@router.delete("/deleteproperty/{id}",status_code=200)
def deleteproperty(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['admin','owner','agent'] :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    property_ = db.query(models.Property).filter(models.Property.id==id).first()

    if not property_:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f'property with id {id} not found')

    db.delete(property_)
    db.commit()

    return {"Message":"Property has been deleted"}

@router.put("/updateproperty/{id}",status_code=status.HTTP_202_ACCEPTED,response_model=schemas.ShowProperty)
def updateproperty(id:int,request:schemas.Property,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['admin','owner','agent'] :
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="unauthorised access")
    
    property_ = db.query(models.Property).filter(models.Property.id==id).first()

    if not property_:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"property with id{id} not found")

    if request.title:
        property_.title = request.title
    
    if request.description:
        property_.description = request.description

    if request.price:
        property_.price = request.price
    
    if request.location:
        property_.location = request.location
    
    if request.property_type in ['house','bungalow','Apartment']:
        property_.property_type = request.property_type

    if request.is_available:
        property_.is_available = request.is_available
   
    db.commit()

    return property_


  






    