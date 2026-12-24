"""
Database Initialization Script
Fill the database with initial data and create test users
"""

import asyncio
from datetime import datetime
from database import db_manager
from config import settings
from simulations import CATALOGUE


async def init_database():
    """Initialize database with required data"""
    
    print("=" * 80)
    print("Initializing Lumora Database")
    print("=" * 80)
    
    try:
        # Connect to database
        print("\n1. Opening the database...")
        await db_manager.connect()
        print("[OK] Connected successfully")
        
        # Create test users
        print("\n2. Creating test users...")
        test_users = [
            {
                "name": "John Doe",
                "user_id": "USER001",
                "email": "john.doe@example.com"
            },
            {
                "name": "Jane Smith",
                "user_id": "USER002",
                "email": "jane.smith@example.com"
            },
            {
                "name": "Test User",
                "user_id": "TEST123",
                "email": "test@example.com"
            }
        ]
        
        for user_data in test_users:
            if await db_manager.get_user(user_data["user_id"]):
                print(f"- Already present: {user_data['user_id']}")
                continue
            try:
                await db_manager.create_vr_user(
                    name=user_data["name"],
                    user_id=user_data["user_id"],
                    email=user_data["email"]
                )
                print(f"[OK] Created user: {user_data['name']} ({user_data['user_id']})")
            except Exception as e:
                print(f"[WARN] User {user_data['user_id']} may already exist: {str(e)}")
        
        # Create simulations
        print("\n3. Creating VR simulations...")
        
        for simulation_type, entry in CATALOGUE.items():
            if await db_manager.get_simulation_by_type(simulation_type):
                print(f"- Already present: {simulation_type}")
                continue
            await db_manager.create_simulation({
                "simulation_type": simulation_type,
                "simulation_code": entry["code"],
                "description": f"{entry['scene']}: {entry['goal'].lower()}",
                "duration_minutes": settings.SIMULATION_DURATION_MINUTES,
                "vr_assets": {"scene": entry["scene"]}
            })
            print(f"[OK] Created simulation: {simulation_type}")
        
        # Verify database setup
        print("\n4. Verifying database setup...")
        stats = await db_manager.get_stats()
        
        print(f"\n[OK] Database Statistics:")
        print(f"  - Users: {stats.get('users_count', 0)}")
        print(f"  - Sessions: {stats.get('sessions_count', 0)}")
        print(f"  - Simulations: {stats.get('simulations_count', 0)}")
        
        print("\n" + "=" * 80)
        print("[OK] Database initialization completed successfully!")
        print("=" * 80)
        
        print("\nTest Credentials:")
        print("-" * 80)
        for user in test_users:
            print(f"Name: {user['name']:<20} | ID: {user['user_id']}")
        print("-" * 80)
        
    except Exception as e:
        print(f"\n[FAIL] Database initialization failed: {str(e)}")
        raise
    
    finally:
        await db_manager.disconnect()
        print("\n[OK] Disconnected from database")


async def clear_database():
    """Clear all collections (use with caution!)"""
    
    response = input("[WARN]  WARNING: This will delete ALL data. Are you sure? (yes/no): ")
    
    if response.lower() != "yes":
        print("[FAIL] Operation cancelled")
        return
    
    print("\nClearing database...")
    
    try:
        await db_manager.connect()
        
        await db_manager.reset()
        print("[OK] All tables cleared")
        
        await db_manager.disconnect()
        
        print("\n[OK] Database cleared successfully")
        
    except Exception as e:
        print(f"[FAIL] Failed to clear database: {str(e)}")


async def show_stats():
    """Show current database statistics"""
    
    try:
        await db_manager.connect()
        
        print("\n" + "=" * 80)
        print("Database Statistics")
        print("=" * 80)
        
        stats = await db_manager.get_system_statistics()
        
        print(f"\nSystem Overview:")
        print(f"  Total Users: {stats.get('total_users', 0)}")
        print(f"  Total Sessions: {stats.get('total_sessions', 0)}")
        print(f"  Active Sessions: {stats.get('active_sessions', 0)}")
        print(f"  Completed Sessions: {stats.get('completed_sessions', 0)}")
        print(f"  Average Session Duration: {stats.get('average_session_duration_minutes', 0):.1f} minutes")
        
        # Get recent sessions
        recent_sessions = await db_manager.get_all_sessions(limit=5)
        
        if recent_sessions:
            print(f"\nRecent Sessions:")
            print("-" * 80)
            for session in recent_sessions:
                print(f"  {session['session_id'][:8]}... | {session['user_name']:<20} | {session['status']}")
            print("-" * 80)
        
        await db_manager.disconnect()
        
    except Exception as e:
        print(f"[FAIL] Failed to get statistics: {str(e)}")


def main():
    """Main function"""
    
    print("\nLumora - Database Manager")
    print("=" * 80)
    print("\nOptions:")
    print("1. Initialize database (create test data)")
    print("2. Clear database (delete all data)")
    print("3. Show statistics")
    print("4. Exit")
    print()
    
    choice = input("Select option (1-4): ").strip()
    
    if choice == "1":
        asyncio.run(init_database())
    elif choice == "2":
        asyncio.run(clear_database())
    elif choice == "3":
        asyncio.run(show_stats())
    elif choice == "4":
        print("Goodbye!")
    else:
        print("Invalid option")


if __name__ == "__main__":
    main()
