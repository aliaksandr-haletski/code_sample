from motor.motor_asyncio import AsyncIOMotorClient

from server.config import MongoDBSettings

mongo_settings = MongoDBSettings()


client = AsyncIOMotorClient(mongo_settings.MONGODB_URI)
database = client[mongo_settings.DATABASE_NAME]


collection = database.get_collection("your_collection_name")
