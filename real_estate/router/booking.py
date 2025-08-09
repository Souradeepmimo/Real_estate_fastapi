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

router = APIRouter(tags=['Booking'])

get_db = database.get_db

@router.post("/createbookings",status_code=status.HTTP_201_CREATED,response_model=schemas.ShowBooking)
def createbookings(request:schemas.ReqBooking,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['buyer','user']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    existing_booking = db.query(models.Booking).filter(models.Booking.user_id==current_user.id,
    models.Booking.property_id==request.property_id).first()

    if existing_booking:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="booking already exist for this property by this")

    property_ = db.query(models.Property).filter(models.Property.id==request.property_id).first()

    if not property_:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f'property  not found')
    

    new_booking = models.Booking(user_id=current_user.id,property_id=request.property_id)

    db.add(new_booking)
    db.commit()
    db.refresh(new_booking)

    if hasattr(current_user,'phoneNumber') and current_user.phoneNumber:
        send_sms.delay(to_number=current_user.phoneNumber,
        message=f" Appointment for {new_booking.property.title} has been booked by the {current_user.username} ")
    else:
        print(" No phone number found for user. SMS not sent.")

    return new_booking


@router.get("bookings/property/{id}",status_code=200,response_model=List[schemas.ShowBooking])
def propertybooking(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['admin','agent'] :
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail = 'unauthorised access')

    cache_key = f"get_bookings_property_{id}" 
    cache_booking = redis_client.get(cache_key)

    if cache_booking:
        print("serve booking from redis cache")
        return json.loads(cache_booking)
    
    bookings = db.query(models.Bookings).filter(models.Bookings.property_id==id).all()

    if not bookings:
        raise HTTPException(status_code = status.HTTP_404_NOT_FOUND,detail='no booking found for this property')
    
    booking_list = [schemas.ShowBooking.form_orm(booking).model_dump() for booking in bookings]
    redis_client.setex(cache_key,60,json.dumps(jsonable_encoder(booking_list)))

    return bookings

@router.get("/bookings/me",status_code=200,response_model=List[schemas.ShowBooking])
def getbooking(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['buyer','user']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    cache_key = f"bookings_{current_user.id}"

    cache_booking = redis_client.get(cache_key)

    if cache_booking:
        print("serving booking from redis cache")
        return json.loads(cache_booking)

    bookings = db.query(models.Booking).filter(models.Booking.user_id==current_user.id).all()

    if not bookings:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no bookings found')

    booking_list = [schemas.ShowBooking.from_orm(booking).model_dump() for booking in bookings]
    redis_client.setex(cache_key,60,json.dumps(jsonable_encoder(booking_list)))

    return bookings

@router.get("/viewbookingsadmin",status_code=200,response_model=List[schemas.ShowBooking])
def viewbookingsadmin(db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role !='admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    cache_booking = redis_client.get('all_booking')
    if cache_booking:
        print("serving booking from redis cache")
        return json.loads(cache_booking)

    all_bookings = db.query(models.Booking).all()

    if not all_bookings:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no booking found')

    booking_list = [schemas.ShowBooking.from_orm(booking).model_dump() for booking in all_bookings]
    redis_client.setex("all_booking",60,json.dumps(jsonable_encoder(booking_list)))

    return all_bookings

@router.get("/bookings/property/{id}",status_code=200,response_model=List[schemas.ShowBooking])
def propertyid(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['agent','admin']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="unauthorised access")

    cache_key = f"bookingproperty_{id}"
    cache_booking = redis_client.get(cache_key)
    if cache_booking:
        print("serving from redis db")
        return json.loads(cache_booking)

    bookings = db.query(models.Booking).filter(models.Booking.property_id==id).all()

    if not bookings:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f"no such property found")

    booking_redis = [schemas.ShowBooking.from_orm(booking).model_dump()for booking in bookings ]
    redis_client.setex(cache_key,60,json.dumps(jsonable_encoder(booking_redis)))

    return bookings

@router.patch('/bookings/{id}/approve',status_code=200)
def approve(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role  not in ['admin' ,'agent']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')
    
    booking_request = db.query(models.Booking).filter(models.Booking.id==id,models.Booking.status=='pending').first()

    if not booking_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail='no booking request found')

    user = db.query(models.User).filter(models.User.id==booking_request.user_id).first()
    property_ = db.query(models.Property).filter(models.Property.id==booking_request.property_id).first()
 
    booking_request.status = 'approved'
    db.commit()

    if hasattr(user,'phoneNumber') and user.phoneNumber:
        send_sms.delay(to_number=user.phoneNumber,
         message=f"Your Booking Request for {property_.title}  has been approved ")
    else :
         print(" No phone number found for user. SMS not sent.")


    return {"Message":"Booking Request Approved"}

@router.patch("/bookings/{id}/reject",status_code=200)
def reject(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role  not in ['admin' ,'agent']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    booking_request = db.query(models.Booking).filter(models.Booking.id==id
    ,models.Booking.status=='pending').first()

    if not booking_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f'booking request not found')  
    
    user = db.query(models.User).filter(models.User.id==booking_request.user_id).first()

    property_ = db.query(models.Property).filter(models.Property.id==booking_request.property_id).first()

    booking_request.status = 'rejected'

    db.commit()

    if hasattr(user,'phoneNumber') and user.phoneNumber:
        send_sms.delay(to_number=user.phoneNumber,
         message=f"Your Booking Request for {property_.title}  has been rejected ")
    else :
         print(" No phone number found for user. SMS not sent.")

    return {"Message":"Your Booking Request has been rejected"}

@router.delete("/deletebookings/{id}",status_code=200)
def deletebookings(id:int,db:Session=Depends(get_db),current_user:schemas.User=Depends(oauth2.get_current_user)):
    if current_user.role not in ['buyer','user']:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail='unauthorised access')

    booking_request = db.query(models.Booking).filter(models.Booking.id==id,
    models.Booking.user_id==current_user.id,models.Booking.status=='pending').first()

    if not booking_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail=f'booking request with id {id} not found')

    if booking_request.user_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="you can only delete your own request")

    property_ = db.query(models.Property).filter(models.Property.id==booking_request.property_id).first()


    db.delete(booking_request)
    db.commit()

    if hasattr(current_user,'phoneNumber') and current_user.phoneNumber:
        send_sms.delay(to_number=current_user.phoneNumber,
        message=f"Appoitment for {property_.title} has been cancelled by {current_user.username}")
    else:
        print(" No phone number found for user. SMS not sent.")

    return {"Message":"Booking Request has been cancelled"}

