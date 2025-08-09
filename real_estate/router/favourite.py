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

router = APIRouter(tags=['Favourites'])
get_db = database.get_db

@router.post("/favourites/{id}",status_code=status.HTTP_201_CREATED,response_model=schemas.ShowFavourites)
def addfavourites(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['buyer','user']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="unauthorised access")
    
    
    existing_favourites = db.query(models.Favourites).filter(models.Favourites.property_id==id,
    models.Favourites.user_id==current_user.id).first()


    if existing_favourites:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='property already added to favourites by the user')

    property_ = db.query(models.Property).filter(models.Property.id==id).first()

    if not property_:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="property not found")

    add_favourites = models.Favourites(user_id=current_user.id,property_id=id)

    db.add(add_favourites)
    db.commit()
    db.refresh(add_favourites)

    return add_favourites

@router.get("/getfavourites",status_code=200,response_model=List[schemas.ShowFavourites])
def getfavourites(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['buyer','user']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    cache_favourites = redis_client.get('all_favourites')

    if cache_favourites:
        print("serving from favourites from redis cache")
        return json.loads(cache_favourites)

    all_favourites = db.query(models.Favourites).filter(models.Favourites.user_id==current_user.id).all()

    if not all_favourites:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no property found in the favourites list')

    favourites_list = [schemas.ShowFavourites.from_orm(favourites).model_dump() for favourites in all_favourites]
    redis_client.setex('all_favourites',60,json.dumps(jsonable_encoder(favourites_list)))


    return all_favourites

@router.delete("/deletefavourites/{id}",status_code=200)
def deletefavourites(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['buyer','user']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    favourites = db.query(models.Favourites).filter(models.Favourites.property_id==id,
    models.Favourites.user_id==current_user.id).first()

    if not favourites:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='property not found in favourites for this user')

    db.delete(favourites)
    db.commit()

    return {"Message":"Property removed from favourites"}
