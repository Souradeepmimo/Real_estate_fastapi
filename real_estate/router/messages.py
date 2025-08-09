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

router = APIRouter(tags=['Messages'])
get_db = database.get_db

@router.post("/postmessages",status_code=200,response_model=schemas.ShowMessages)
def postmessages(request:schemas.Contact_Message,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['buyer','user']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    property_ = db.query(models.Property).filter(models.Property.id==request.property_id).first()

    if not property_:
        raise HTTPException(status_code = status.HTTP_404_NOT_FOUND,detail="property not found")

    new_message = models.Contact_Message(user_id=current_user.id,property_id=request.property_id,
    message=request.message)

    db.add(new_message)
    db.commit()
    db.refresh(new_message)

    return new_message

@router.get("/getmessages",status_code=200,response_model=List[schemas.ShowMessages])
def getmessages(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role!='admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    all_messages = db.query(models.Contact_Message).all()

    if not all_messages:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no messages found')

    return all_messages


@router.get("/getmessages/me",status_code=200,response_model=List[schemas.ShowMessagesForUser])
def getmessagesforuser(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    
    all_messages = db.query(models.Contact_Message).filter(models.Contact_Message.user_id==current_user.id).all()

    if not all_messages:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no messages found for you')

    return all_messages

@router.get("/messages/property/{id}",status_code=200,response_model=List[schemas.Propertymessage])
def propertymessage(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['admin','agent']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    property_message = db.query(models.Contact_Message).filter(models.Contact_Message.property_id==id).all()

    if not property_message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="no message found for this property")

    return property_message

@router.delete("/deletemessage/{id}",status_code=200)
def deletemessage(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):

    message = db.query(models.Contact_Message).filter(models.Contact_Message.id==id,
    models.Contact_Message.user_id==current_user.id).first()

    if not message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no message found')

    db.delete(message)
    db.commit()

    return {"Message":"Message has been deleted"}
