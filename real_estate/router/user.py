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

router = APIRouter(tags=['User'])

get_db = database.get_db

@router.post("/register",status_code=status.HTTP_201_CREATED,response_model=schemas.ResUser)
def register(request:schemas.User,db:Session=Depends(get_db)):

    existing_user = db.query(models.User).filter(models.User.email==request.email).first()

    if existing_user:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="user with same email already exist")

    hashedpassword = hashing.Hash.bcrypt(request.password)

    user = models.User(username=request.username,email=request.email,password=hashedpassword,phoneNumber=request.phoneNumber,
           role=request.role)

    db.add(user)
    db.commit()
    db.refresh(user)

    try:
        send_email.delay(
            receiver=request.email,
            subject = "Welcome to Bradley Real Esate",
            content=f"""Hi {request.username},

                    Thank you for registering as {request.role} at Bradley Estate App! 

                    You can now log in and start booking for properties.

                    Best regards,  
                    Team Bradley Estate App"""
        )
    except Exception as e:
        print(f"failed to send welcome mail {e}")
    
    return user

@router.put("/auth/update",status_code=status.HTTP_202_ACCEPTED,response_model=schemas.ResUser)
def updateuser(request:schemas.UpdateUser,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    user = db.query(models.User).filter(models.User.id==current_user.id).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

    if request.username:
        user.username = request.username

    if request.email:
        user.email = request.email
    
    if request.phoneNumber:
        user.phoneNumber = request.phoneNumber

    db.commit()

    return user

@router.delete("/auth/delete",status_code=200)
def deleteuser(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    user = db.query(models.User).filter(models.User.id == current_user.id).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

    db.delete(user)
    db.commit()

    return {"Message":"User account have been deleted"}
    

