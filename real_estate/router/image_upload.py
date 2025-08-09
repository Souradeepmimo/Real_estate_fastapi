from fastapi import FastAPI, UploadFile, File
import shutil
import os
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
import cloudinary.uploader
from real_estate.task.cloudinary_config import cloudinary

router = APIRouter(tags=['Image_Upload'])

get_db = database.get_db

@router.post("/properties/{id}/images",status_code=200,response_model=List[schemas.PropertyImage])
async def uploadimage(id:int,db:Session=Depends(get_db),files:List[UploadFile]=File(...),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in['owner','agent','admin']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    property_ = db.query(models.Property).filter(models.Property.id==id).first()

    if not property_:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="property not found")

    image_urls = []

    for file in files:
        result = cloudinary.uploader.upload(file.file,folder=f'properties/{id}')
        image_upload = models.PropertyImage(user_id=current_user.id,url=result['secure_url'],
        property_id=id)
        db.add(image_upload)
        image_urls.append(image_upload)

    db.commit()
   

    return image_urls

@router.delete("/properties/images/{image_id}",status_code=200)
def deleteimage(image_id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['owner','agent', 'admin']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    image = db.query(models.PropertyImage).filter(models.PropertyImage.id==image_id,
    models.PropertyImage.user_id==current_user.id).first()

    if not image:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f'image not found')

    db.delete(image)
    db.commit()

    return {"Message":"Image has been deleted"}



