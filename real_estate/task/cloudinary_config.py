import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv
import os

load_dotenv()

print("Cloud name:", os.getenv("cloud_name"))
print("API key:", os.getenv("api_key"))
print("API secret:", os.getenv("api_secret"))

cloudinary.config(
    cloud_name=os.getenv("cloud_name"),
    api_key=os.getenv("api_key"),
    api_secret=os.getenv("api_secret")

)