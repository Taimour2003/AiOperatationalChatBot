import os
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Apne existing module imports
from app.database import Base, get_db
from app.main import handle_chatbot_message  # Jahan aapne dispatcher logic rakha hai

load_dotenv()

# =====================================================================
# 🛠️ TEST DATABASE SETUP (InMemory SQLite for safe testing)
# =====================================================================
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"  # Temp database jo ram me chalega
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def run_integration_tests():
    print("\n" + "="*60)
    print("🚀 RUNNING PHASE 3: INTEGRATION & DISPATCHER TESTS")
    print("="*60)
    
    # Tables create karein temporary DB mein
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    try:
        # -----------------------------------------------------------------
        # TEST 1: End-to-End ADD Command via Chatbot
        # -----------------------------------------------------------------
        print("\n--- 📝 TEST 1: Natural Language User Insertion ---")
        prompt_add = "Kindly add a new user named Robert Downey with email robert@mcu.com and phone +123456"
        print(f"[Admin Chatbot Command]: '{prompt_add}'")
        
        # Calling our orchestrator dispatcher
        response_add = handle_chatbot_message(db, prompt_add)
        print(f"📦 [Dispatcher Response]:\n{json.dumps(response_add, indent=4, default=str)}")
        
        # Verify directly from Database if user exists now
        from app.repository import UserRepository
        db_user = UserRepository.find_user_by_any_identifier(db, "robert@mcu.com")
        if db_user:
            print(f"✅ Success: DB Verification Passed! User '{db_user[0].name}' found in database table.")
        else:
            print("❌ Failure: User was parsed but not found in Database.")

        # -----------------------------------------------------------------
        # TEST 2: End-to-End UPDATE Command via Chatbot
        # -----------------------------------------------------------------
        print("\n--- 🔄 TEST 2: Natural Language User Mutation ---")
        prompt_update = "Hey, please update Robert Downey's city to Malibu"
        print(f"[Admin Chatbot Command]: '{prompt_update}'")
        
        response_update = handle_chatbot_message(db, prompt_update)
        print(f"📦 [Dispatcher Response]:\n{json.dumps(response_update, indent=4, default=str)}")
        
        # Verify database mutation
        updated_user = UserRepository.find_user_by_any_identifier(db, "robert@mcu.com")[0]
        if updated_user.city == "Malibu":
            print(f"✅ Success: DB Verification Passed! City successfully mutated to '{updated_user.city}'.")
        else:
            print(f"❌ Failure: City mutation failed. Found: {updated_user.city}")

        # -----------------------------------------------------------------
        # TEST 3: End-to-End DELETE Command via Chatbot
        # -----------------------------------------------------------------
        print("\n--- 🗑️ TEST 3: Natural Language User Removal ---")
        prompt_delete = "Can you remove the user with email robert@mcu.com"
        print(f"[Admin Chatbot Command]: '{prompt_delete}'")
        
        response_delete = handle_chatbot_message(db, prompt_delete)
        print(f"📦 [Dispatcher Response]:\n{json.dumps(response_delete, indent=4, default=str)}")
        
        # Verify deletion
        deleted_user_check = UserRepository.find_user_by_any_identifier(db, "robert@mcu.com")
        if not deleted_user_check:
            print("✅ Success: DB Verification Passed! User completely wiped out from database.")
        else:
            print("❌ Failure: User still exists in database tables.")

    except Exception as e:
        print(f"\n💥 CRITICAL TEST CRASH: {str(e)}")
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        print("\n" + "="*60)
        print("🏁 INTEGRATION TESTS COMPLETED")
        print("="*60)

if __name__ == "__main__":
    run_integration_tests()