from sqlalchemy import Column, Integer, String,ForeignKey, DateTime,Date,Time,Boolean,Text
from real_estate.database import Base
from sqlalchemy.orm import relationship
from datetime import datetime 

class User(Base):
    __tablename__="users"

    id = Column(Integer,primary_key=True,index=True)
    username = Column(String,nullable=False)
    email = Column(String,nullable=False)
    password = Column(String,nullable=False)
    phoneNumber = Column(String,nullable=False)
    role = Column(String,default='user')
    created_at = Column(DateTime,default=datetime.utcnow)

    property = relationship('Property',back_populates='listed_by_user')
    booking = relationship('Booking',back_populates='user')
    favourites = relationship('Favourites',back_populates='user')
    messages = relationship('Contact_Message',back_populates='user')
    

class Property(Base):
    __tablename__ = "property"

    id = Column(Integer,primary_key=True,index=True)
    title = Column(String)
    description = Column(String)
    price = Column(Integer)
    location = Column(String)
    property_type = Column(String,default='house')    
    listed_by = Column(Integer,ForeignKey('users.id'),nullable=False)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime,default=datetime.utcnow)

    listed_by_user = relationship('User',back_populates='property')
    booked_details = relationship('Booking',back_populates='property')
    favourites = relationship('Favourites',back_populates='property')
    messages = relationship('Contact_Message',back_populates='property')
    property_image = relationship('PropertyImage',back_populates='property')

class PropertyImage(Base):
    __tablename__ = 'propertyimage'

    id = Column(Integer,primary_key=True,index=True)
    url = Column(String)
    property_id = Column(Integer,ForeignKey('property.id'),nullable=False)
    user_id = Column(Integer,ForeignKey('users.id'),nullable=False)

    property = relationship('Property',back_populates='property_image')
    uploader = relationship('User')


class Booking(Base):
    __tablename__ = "booking"

    id = Column(Integer,primary_key=True,index=True)
    user_id = Column(Integer,ForeignKey('users.id'),nullable=False)
    property_id = Column(Integer,ForeignKey('property.id'),nullable=False)
    status = Column(String,default='pending')
    created_at = Column(DateTime,default=datetime.utcnow)

    user = relationship('User',back_populates='booking')
    property = relationship('Property',back_populates='booked_details')

    

class Favourites(Base):
    __tablename__ = 'favourites'

    id = Column(Integer,primary_key=True,index=True)
    user_id = Column(Integer,ForeignKey('users.id'),nullable=False)
    property_id = Column(Integer,ForeignKey('property.id'),nullable=False)
    created_at = Column(DateTime,default=datetime.utcnow)


    user = relationship('User',back_populates='favourites')
    property =relationship('Property',back_populates='favourites')

class Contact_Message(Base):
    __tablename__ = 'contact_messages'

    id = Column(Integer,primary_key=True,index=True)
    user_id = Column(Integer,ForeignKey('users.id'),nullable=False)
    property_id = Column(Integer,ForeignKey('property.id'),nullable=False)
    message = Column(String)
    sent_at = Column(DateTime,default=datetime.utcnow)

    user = relationship('User',back_populates='messages')
    property = relationship('Property',back_populates='messages')