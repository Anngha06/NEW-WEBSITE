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

    def test_options_endpoint(self):
        """Test options endpoint for enums"""
        success, response = self.run_test(
            "Get Options/Enums",
            "GET",
            "/options",
            200
        )
        if success:
            expected_keys = ['owners', 'collab_types', 'mou_statuses', 'states', 'investor_stages', 
                           'investor_types', 'issue_categories', 'issue_priorities', 'issue_statuses',
                           'general_categories', 'general_statuses', 'general_priorities']
            missing_keys = [key for key in expected_keys if key not in response]
            if missing_keys:
                print(f"   ⚠️  Missing option keys: {missing_keys}")
                return False
            print(f"   ✅ All expected option keys present")
        return success

    def test_create_collaboration(self, institute_name, event_name, collab_type):
        """Create a collaboration"""
        success, response = self.run_test(
            f"Create Collaboration - {institute_name}",
            "POST",
            "/collabs",
            200,
            data={
                "institute_name": institute_name,
                "event_name": event_name,
                "collab_type": collab_type,
                "event_start_date": "2025-11-01",
                "event_end_date": "2025-11-02",
                "assigned_owner": "Admin",
                "poc_names": [],
                "proof_upload_links": []
            }
        )
        if success and 'id' in response:
            self.created_collabs.append(response['id'])
            return response['id']
        return None

    def test_get_collaborations(self, filters=None):
        """Get collaborations with optional filters"""
        params = filters or {}
        success, response = self.run_test(
            f"Get Collaborations" + (f" with filters {params}" if params else ""),
            "GET",
            "/collabs",
            200,
            params=params
        )
        return success, response if isinstance(response, list) else []

    def test_collab_quick_update(self, collab_id, mou_status, next_follow_up_date):
        """Test collaboration quick update"""
        success, response = self.run_test(
            f"Collab Quick Update - {collab_id}",
            "POST",
            f"/collabs/{collab_id}/quick-update",
            200,
            data={
                "mou_status": mou_status,
                "next_follow_up_date": next_follow_up_date,
                "actor": "Admin"
            }
        )
        return success

    def test_create_investor(self, investor_name, organization_name, investor_type):
        """Create an investor"""
        success, response = self.run_test(
            f"Create Investor - {investor_name}",
            "POST",
            "/investors",
            200,
            data={
                "investor_name": investor_name,
                "organization_name": organization_name,
                "investor_type": investor_type,
                "stage": "Reached Out",
                "investment_range_lakhs": 50.0,
                "owner": "Admin",
                "documents_links": [],
                "follow_up_history": []
            }
        )
        if success and 'id' in response:
            self.created_investors.append(response['id'])
            return response['id']
        return None

    def test_get_investors(self, filters=None):
        """Get investors with optional filters"""
        params = filters or {}
        success, response = self.run_test(
            f"Get Investors" + (f" with filters {params}" if params else ""),
            "GET",
            "/investors",
            200,
            params=params
        )
        return success, response if isinstance(response, list) else []

    def test_investor_quick_update(self, investor_id, stage, next_meeting_date):
        """Test investor quick update"""
        success, response = self.run_test(
            f"Investor Quick Update - {investor_id}",
            "POST",
            f"/investors/{investor_id}/quick-update",
            200,
            data={
                "stage": stage,
                "next_meeting_date": next_meeting_date,
                "actor": "Admin"
            }
        )
        return success

    def test_create_tech_issue(self, title, category, priority):
        """Create a tech issue"""
        success, response = self.run_test(
            f"Create Tech Issue - {title}",
            "POST",
            "/tech-issues",
            200,
            data={
                "title": title,
                "category": category,
                "priority": priority,
                "status": "Pending",
                "assigned_dev": "Admin",
                "reported_by": "Admin",
                "proof_links": []
            }
        )
        if success and 'id' in response:
            self.created_tech_issues.append(response['id'])
            return response['id']
        return None

    def test_get_tech_issues(self, filters=None):
        """Get tech issues with optional filters"""
        params = filters or {}
        success, response = self.run_test(
            f"Get Tech Issues" + (f" with filters {params}" if params else ""),
            "GET",
            "/tech-issues",
            200,
            params=params
        )
        return success, response if isinstance(response, list) else []

    def test_tech_issue_quick_update(self, issue_id, status, priority):
        """Test tech issue quick update"""
        success, response = self.run_test(
            f"Tech Issue Quick Update - {issue_id}",
            "POST",
            f"/tech-issues/{issue_id}/quick-update",
            200,
            data={
                "status": status,
                "priority": priority
            }
        )
        return success

    def test_create_general_task(self, title, category, assigned_to):
        """Create a general task"""
        success, response = self.run_test(
            f"Create General Task - {title}",
            "POST",
            "/general-tasks",
            200,
            data={
                "title": title,
                "category": category,
                "assigned_to": assigned_to,
                "status": "To-Do",
                "priority": "Medium",
                "due_date": "2025-11-15",
                "attachments_links": []
            }
        )
        if success and 'id' in response:
            self.created_general_tasks.append(response['id'])
            return response['id']
        return None

    def test_get_general_tasks(self, filters=None):
        """Get general tasks with optional filters"""
        params = filters or {}
        success, response = self.run_test(
            f"Get General Tasks" + (f" with filters {params}" if params else ""),
            "GET",
            "/general-tasks",
            200,
            params=params
        )
        return success, response if isinstance(response, list) else []

    def test_general_task_quick_update(self, task_id, status, priority):
        """Test general task quick update"""
        success, response = self.run_test(
            f"General Task Quick Update - {task_id}",
            "POST",
            f"/general-tasks/{task_id}/quick-update",
            200,
            data={
                "status": status,
                "priority": priority
            }
        )
        return success

    def test_admin_summary(self):
        """Test admin summary endpoint"""
        success, response = self.run_test(
            "Admin Summary",
            "GET",
            "/admin/summary",
            200
        )
        if success:
            expected_keys = ['total_collaborations', 'total_mou_signed', 'events_this_month',
                           'pending_deliverables', 'investor_active_conversations', 
                           'investor_decks_shared', 'calls_this_week', 'total_expected_investment',
                           'bugs_resolved_this_week']
            missing_keys = [key for key in expected_keys if key not in response]
            if missing_keys:
                print(f"   ⚠️  Missing summary keys: {missing_keys}")
                return False
            print(f"   ✅ All expected summary keys present")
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

        # Clean up new module data (no delete endpoints, so we leave them)
        print(f"   Created {len(self.created_collabs)} collaborations")
        print(f"   Created {len(self.created_investors)} investors") 
        print(f"   Created {len(self.created_tech_issues)} tech issues")
        print(f"   Created {len(self.created_general_tasks)} general tasks")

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

        # Test 13: Options Endpoint
        if not tester.test_options_endpoint():
            print("❌ Options endpoint failed")
            return 1

        # Test 14: Create Collaboration
        collab_id = tester.test_create_collaboration(
            "Test University",
            "Tech Fest 2025", 
            "Fest"
        )
        if not collab_id:
            print("❌ Collaboration creation failed")
            return 1

        # Test 15: Get Collaborations
        success, collabs = tester.test_get_collaborations()
        if not success or len(collabs) < 1:
            print("❌ Getting collaborations failed")
            return 1

        # Test 16: Get Collaborations with filters
        success, filtered_collabs = tester.test_get_collaborations({"collab_type": "Fest"})
        if not success:
            print("❌ Getting filtered collaborations failed")
            return 1

        # Test 17: Collaboration Quick Update
        if not tester.test_collab_quick_update(collab_id, "Signed", "2025-11-10"):
            print("❌ Collaboration quick update failed")
            return 1

        # Test 18: Create Investor
        investor_id = tester.test_create_investor(
            "John Doe",
            "ABC Ventures",
            "VC"
        )
        if not investor_id:
            print("❌ Investor creation failed")
            return 1

        # Test 19: Get Investors
        success, investors = tester.test_get_investors()
        if not success or len(investors) < 1:
            print("❌ Getting investors failed")
            return 1

        # Test 20: Get Investors with filters
        success, filtered_investors = tester.test_get_investors({"investor_type": "VC"})
        if not success:
            print("❌ Getting filtered investors failed")
            return 1

        # Test 21: Investor Quick Update
        if not tester.test_investor_quick_update(investor_id, "Call Done", "2025-11-12"):
            print("❌ Investor quick update failed")
            return 1

        # Test 22: Create Tech Issue
        issue_id = tester.test_create_tech_issue(
            "Fix login bug",
            "Frontend",
            "High"
        )
        if not issue_id:
            print("❌ Tech issue creation failed")
            return 1

        # Test 23: Get Tech Issues
        success, issues = tester.test_get_tech_issues()
        if not success or len(issues) < 1:
            print("❌ Getting tech issues failed")
            return 1

        # Test 24: Get Tech Issues with filters
        success, filtered_issues = tester.test_get_tech_issues({"priority": "High"})
        if not success:
            print("❌ Getting filtered tech issues failed")
            return 1

        # Test 25: Tech Issue Quick Update
        if not tester.test_tech_issue_quick_update(issue_id, "In Progress", "Critical"):
            print("❌ Tech issue quick update failed")
            return 1

        # Test 26: Create General Task
        general_task_id = tester.test_create_general_task(
            "Update website content",
            "Marketing",
            "Admin"
        )
        if not general_task_id:
            print("❌ General task creation failed")
            return 1

        # Test 27: Get General Tasks
        success, general_tasks = tester.test_get_general_tasks()
        if not success or len(general_tasks) < 1:
            print("❌ Getting general tasks failed")
            return 1

        # Test 28: Get General Tasks with filters
        success, filtered_general = tester.test_get_general_tasks({"assigned_to": "Admin"})
        if not success:
            print("❌ Getting filtered general tasks failed")
            return 1

        # Test 29: General Task Quick Update
        if not tester.test_general_task_quick_update(general_task_id, "In Progress", "High"):
            print("❌ General task quick update failed")
            return 1

        # Test 30: Admin Summary (should show updated counts)
        success, admin_summary = tester.test_admin_summary()
        if not success:
            print("❌ Admin summary failed")
            return 1

        print(f"\n📊 Admin Summary Results:")
        print(f"   Total collaborations: {admin_summary.get('total_collaborations', 0)}")
        print(f"   MoUs signed: {admin_summary.get('total_mou_signed', 0)}")
        print(f"   Events this month: {admin_summary.get('events_this_month', 0)}")
        print(f"   Active investor conversations: {admin_summary.get('investor_active_conversations', 0)}")
        print(f"   Expected investment: {admin_summary.get('total_expected_investment', 0)} Lakhs")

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