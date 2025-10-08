import requests
import sys
from datetime import datetime, timedelta
import json

class TaskSyncAPITester:
    def __init__(self, base_url="https://tasksync-4.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_tasks = []
        self.created_meetings = []
        self.created_collabs = []
        self.created_investors = []
        self.created_tech_issues = []
        self.created_general_tasks = []

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None):
        """Run a single API test"""
        url = f"{self.api_url}{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, params=params)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                except:
                    print(f"   Response: {response.text[:200]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")

            return success, response.json() if response.text and response.status_code < 500 else {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test backend health endpoint"""
        success, response = self.run_test(
            "Backend Health Check",
            "GET",
            "/",
            200
        )
        return success and response.get('message') == 'TaskSync API ready'

    def test_create_task(self, title, description, assigned_to, date, priority="medium"):
        """Create a task"""
        success, response = self.run_test(
            f"Create Task - {title}",
            "POST",
            "/tasks",
            200,
            data={
                "title": title,
                "description": description,
                "assigned_to": assigned_to,
                "date": date,
                "priority": priority
            }
        )
        if success and 'id' in response:
            self.created_tasks.append(response['id'])
            return response['id']
        return None

    def test_get_tasks(self, date, assigned_to=None):
        """Get tasks by date and optionally by assignee"""
        params = {"date": date}
        if assigned_to:
            params["assigned_to"] = assigned_to
            
        success, response = self.run_test(
            f"Get Tasks for {date}" + (f" assigned to {assigned_to}" if assigned_to else ""),
            "GET",
            "/tasks",
            200,
            params=params
        )
        return success, response if isinstance(response, list) else []

    def test_mark_task_done(self, task_id):
        """Mark a task as done"""
        success, response = self.run_test(
            f"Mark Task Done - {task_id}",
            "POST",
            f"/tasks/{task_id}/mark-done",
            200
        )
        return success and response.get('status') == 'done'

    def test_mark_task_deleted(self, task_id):
        """Mark a task as deleted"""
        success, response = self.run_test(
            f"Mark Task Deleted - {task_id}",
            "POST",
            f"/tasks/{task_id}/mark-deleted",
            200
        )
        return success and response.get('status') == 'deleted'

    def test_create_meeting(self, title, agenda, date, start_time, end_time, participants):
        """Create a meeting"""
        success, response = self.run_test(
            f"Create Meeting - {title}",
            "POST",
            "/meetings",
            200,
            data={
                "title": title,
                "agenda": agenda,
                "date": date,
                "start_time": start_time,
                "end_time": end_time,
                "participants": participants
            }
        )
        if success and 'id' in response:
            self.created_meetings.append(response['id'])
            return response['id']
        return None

    def test_get_meetings(self, date, participant=None):
        """Get meetings by date and optionally by participant"""
        params = {"date": date}
        if participant:
            params["participant"] = participant
            
        success, response = self.run_test(
            f"Get Meetings for {date}" + (f" with participant {participant}" if participant else ""),
            "GET",
            "/meetings",
            200,
            params=params
        )
        return success, response if isinstance(response, list) else []

    def test_mark_meeting_attended(self, meeting_id, user):
        """Mark a meeting as attended by user"""
        success, response = self.run_test(
            f"Mark Meeting Attended - {meeting_id} by {user}",
            "POST",
            f"/meetings/{meeting_id}/mark-attended",
            200,
            params={"user": user}
        )
        return success

    def test_mark_meeting_missed(self, meeting_id, user):
        """Mark a meeting as missed by user"""
        success, response = self.run_test(
            f"Mark Meeting Missed - {meeting_id} by {user}",
            "POST",
            f"/meetings/{meeting_id}/mark-missed",
            200,
            params={"user": user}
        )
        return success

    def test_day_summary(self, user, date):
        """Get day summary for user"""
        success, response = self.run_test(
            f"Day Summary for {user} on {date}",
            "GET",
            "/summary",
            200,
            params={"user": user, "date": date}
        )
        return success, response

    def cleanup(self):
        """Clean up created test data"""
        print("\n🧹 Cleaning up test data...")
        
        # Delete created meetings
        for meeting_id in self.created_meetings:
            try:
                requests.delete(f"{self.api_url}/meetings/{meeting_id}")
                print(f"   Deleted meeting {meeting_id}")
            except:
                pass
        
        # Note: Tasks can't be deleted, only marked as deleted
        for task_id in self.created_tasks:
            try:
                requests.post(f"{self.api_url}/tasks/{task_id}/mark-deleted")
                print(f"   Marked task {task_id} as deleted")
            except:
                pass

def main():
    # Setup
    tester = TaskSyncAPITester()
    today = datetime.now().strftime('%Y-%m-%d')
    tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    
    print("🚀 Starting TaskSync API Tests")
    print(f"   Base URL: {tester.base_url}")
    print(f"   Test Date: {today}")

    try:
        # Test 1: Backend Health Check
        if not tester.test_health_check():
            print("❌ Health check failed, stopping tests")
            return 1

        # Test 2: Create Tasks
        task1_id = tester.test_create_task(
            "Test Task 1", 
            "This is a test task for Shruti", 
            "Shruti", 
            today, 
            "high"
        )
        
        task2_id = tester.test_create_task(
            "Test Task 2", 
            "This is a test task for Annagha", 
            "Annagha", 
            today, 
            "medium"
        )

        if not task1_id or not task2_id:
            print("❌ Task creation failed, stopping tests")
            return 1

        # Test 3: Get Tasks by Date
        success, tasks = tester.test_get_tasks(today)
        if not success or len(tasks) < 2:
            print("❌ Getting tasks by date failed")
            return 1

        # Test 4: Get Tasks by Date and Assignee
        success, shruti_tasks = tester.test_get_tasks(today, "Shruti")
        if not success or len(shruti_tasks) < 1:
            print("❌ Getting tasks by assignee failed")
            return 1

        # Test 5: Mark Task Done
        if not tester.test_mark_task_done(task1_id):
            print("❌ Marking task done failed")
            return 1

        # Test 6: Mark Task Deleted
        if not tester.test_mark_task_deleted(task2_id):
            print("❌ Marking task deleted failed")
            return 1

        # Test 7: Create Meeting
        meeting1_id = tester.test_create_meeting(
            "Test Meeting 1",
            "Discussing test scenarios",
            today,
            "10:00",
            "11:00",
            ["Shruti", "Annagha"]
        )

        meeting2_id = tester.test_create_meeting(
            "Test Meeting 2 - Conflict",
            "This should conflict with meeting 1",
            today,
            "10:30",
            "11:30",
            ["Shruti"]
        )

        if not meeting1_id or not meeting2_id:
            print("❌ Meeting creation failed")
            return 1

        # Test 8: Get Meetings by Date
        success, meetings = tester.test_get_meetings(today)
        if not success or len(meetings) < 2:
            print("❌ Getting meetings by date failed")
            return 1

        # Test 9: Get Meetings by Participant
        success, shruti_meetings = tester.test_get_meetings(today, "Shruti")
        if not success or len(shruti_meetings) < 2:
            print("❌ Getting meetings by participant failed")
            return 1

        # Test 10: Mark Meeting Attended
        if not tester.test_mark_meeting_attended(meeting1_id, "Shruti"):
            print("❌ Marking meeting attended failed")
            return 1

        # Test 11: Mark Meeting Missed
        if not tester.test_mark_meeting_missed(meeting2_id, "Shruti"):
            print("❌ Marking meeting missed failed")
            return 1

        # Test 12: Day Summary with Conflicts
        success, summary = tester.test_day_summary("Shruti", today)
        if not success:
            print("❌ Getting day summary failed")
            return 1

        # Verify summary structure
        expected_keys = ['user', 'date', 'pending_tasks', 'completed_tasks', 'deleted_tasks', 
                        'scheduled_meetings', 'attended_meetings', 'missed_meetings', 'conflicts']
        
        missing_keys = [key for key in expected_keys if key not in summary]
        if missing_keys:
            print(f"❌ Summary missing keys: {missing_keys}")
            return 1

        # Check for conflicts (should have at least 1 due to overlapping meetings)
        if len(summary.get('conflicts', [])) == 0:
            print("⚠️  Warning: Expected conflicts but found none")

        print(f"\n📊 Summary Results:")
        print(f"   Pending tasks: {len(summary.get('pending_tasks', []))}")
        print(f"   Completed tasks: {len(summary.get('completed_tasks', []))}")
        print(f"   Deleted tasks: {len(summary.get('deleted_tasks', []))}")
        print(f"   Scheduled meetings: {len(summary.get('scheduled_meetings', []))}")
        print(f"   Attended meetings: {len(summary.get('attended_meetings', []))}")
        print(f"   Missed meetings: {len(summary.get('missed_meetings', []))}")
        print(f"   Conflicts: {len(summary.get('conflicts', []))}")

    finally:
        # Cleanup
        tester.cleanup()

    # Print final results
    print(f"\n📊 Final Test Results: {tester.tests_passed}/{tester.tests_run} passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All backend tests passed!")
        return 0
    else:
        print("❌ Some backend tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())