import os
import re
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

import bcrypt
from bson import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING
from pymongo.collection import Collection
from pymongo.errors import PyMongoError, DuplicateKeyError

load_dotenv()
MONGO_URI = os.environ.get("MONGODB_URI", "mongodb://localhost:27017")
DB_NAME = os.environ.get("MONGODB_DB_NAME", "fairlex")

SUMMARIZER_CATEGORIES = [
    "Educational", "Governmental", "Financial", "Healthcare",
    "Creating a new account", "Purchasing a product or service",
    "Employment", "Other",
]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class fairlexDB:
    def __init__(self, uri: str = MONGO_URI, db_name: str = DB_NAME):
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[db_name]
        self.users: Collection = self.db["users"]
        self.summarizer_logs: Collection = self.db["summarizer_logs"]
        self.breach_results: Collection = self.db["breach_results"]
        self._ensure_indexes()

    def _ensure_indexes(self):
        self.users.create_index([("email", ASCENDING)], unique=True)
        self.summarizer_logs.create_index([("email", ASCENDING), ("timestamp", ASCENDING)])
        self.breach_results.create_index([("email", ASCENDING), ("checked_at", ASCENDING)])

    # ---------- accounts ----------
    def create_user(self, email: str, password: str, name: Optional[str] = None) -> str:
        email = email.strip().lower()
        if not EMAIL_RE.match(email):
            raise ValueError("Please enter a valid email address.")
        if not (8 <= len(password.encode()) <= 72):
            raise ValueError("Password must be 8 to 72 characters.")
        doc = {
            "email": email,
            "name": name.strip() if name else None,
            "password_hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
            "created_at": datetime.now(timezone.utc),
        }
        try:
            self.users.insert_one(doc)
        except DuplicateKeyError:
            raise ValueError("An account with this email already exists.")
        return email

    def verify_user(self, email: str, password: str) -> bool:
        user = self.users.find_one({"email": email.strip().lower()})
        if not user or not user.get("password_hash"):
            return False
        try:
            return bcrypt.checkpw(password.encode()[:72], user["password_hash"].encode())
        except ValueError:
            return False

    def delete_user(self, email: str) -> None:
        email = email.strip().lower()
        self.summarizer_logs.delete_many({"email": email})
        self.breach_results.delete_many({"email": email})
        self.users.delete_one({"email": email})

    # ---------- saved summaries ----------
    def log_summary(self, email: str, category: str, summary: str) -> str:
        """Saves only the summary, its category and the date. Never the original document."""
        if category not in SUMMARIZER_CATEGORIES:
            raise ValueError(f"Unknown category '{category}'.")
        doc = {
            "email": email.strip().lower(),
            "category": category,
            "summary": summary,
            "timestamp": datetime.now(timezone.utc),
        }
        return str(self.summarizer_logs.insert_one(doc).inserted_id)

    def get_user_logs(self, email: str, limit: int = 20) -> List[Dict[str, Any]]:
        cursor = (self.summarizer_logs.find({"email": email.strip().lower()})
                  .sort("timestamp", -1).limit(limit))
        out = []
        for d in cursor:
            d["id"] = str(d.pop("_id"))
            out.append(d)
        return out

    def delete_summary(self, email: str, summary_id: str) -> bool:
        try:
            oid = ObjectId(summary_id)
        except InvalidId:
            return False
        r = self.summarizer_logs.delete_one({"_id": oid, "email": email.strip().lower()})
        return r.deleted_count == 1

    # ---------- breach results (for later) ----------
    def save_breach_results(self, email: str, breaches: List[Dict[str, Any]]) -> str:
        doc = {"email": email.strip().lower(), "breaches": breaches,
               "checked_at": datetime.now(timezone.utc)}
        return str(self.breach_results.insert_one(doc).inserted_id)

    def get_breach_result(self, email: str) -> Optional[Dict[str, Any]]:
        return self.breach_results.find_one(
            {"email": email.strip().lower()}, {"_id": 0}, sort=[("checked_at", -1)])


def get_db() -> fairlexDB:
    try:
        return fairlexDB()
    except PyMongoError as e:
        raise RuntimeError(f"Could not connect to MongoDB: {e}")

   


