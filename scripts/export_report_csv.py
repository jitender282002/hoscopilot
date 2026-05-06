
import csv
import os

JIRA_CSV_PATH = '/Users/mobcoderid-226/Documents/acuron/acuron.ai/be/acuron-be/.docs/jira_tickets/Jira.csv'
OUTPUT_CSV_PATH = '/Users/mobcoderid-226/Documents/acuron/acuron.ai/be/acuron-be/Jira_Engineering_Alignment_Report.csv'

def generate_csv_report():
    # Knowledge Map from previous steps
    kb = {
        'AC-28': ('Missing', 'No login policy code found.', 'Implement Login Policies'),
        'AC-30': ('Missing', 'No social login configuration.', 'Implement Social Login Config'),
        'AC-32': ('Implemented', 'RBAC logic present.', 'Move to QA'),
        'AC-34': ('Implemented', 'User list APIs present.', 'Move to QA'),
        'AC-36': ('Implemented', 'Invitation system present.', 'Move to QA'),
        'AC-38': ('Implemented', 'Invite tracking present.', 'Move to QA'),
        'AC-40': ('Implemented', 'Role change logic present.', 'Move to QA'),
        'AC-42': ('Implemented', 'User deactivation logic present.', 'Move to QA'),
        'AC-44': ('Implemented', 'Admin password reset link logic present.', 'Update Jira Status (Done/QA)'),
        'AC-46': ('Missing', 'No force logout endpoint.', 'Implement Force Logout'),
        'AC-48': ('Missing', 'No MFA reset endpoint.', 'Implement MFA Reset'),
        'AC-50': ('Implemented', 'Custom roles logic present.', 'Move to QA'),
        'AC-52': ('Missing', 'Frontend/Dashboard specific backend pending.', 'Implement Dashboard Backend'),
        'AC-54': ('Implemented', 'Audit trail system present.', 'Move to QA'),
        'AC-56': ('Implemented', 'Notification rules system present.', 'Update Jira Status (Done/QA)'),
        'AC-58': ('Missing', 'No OAuth/Aprima integration.', 'Implement Exernal Integrations'),
        'AC-63': ('Implemented', 'Super Admin Auth flow present. Blocker (SES) Resolved.', 'Move to QA'),
        'AC-66': ('Implemented', 'Org CRUD present.', 'Move to QA'),
        'AC-68': ('Implemented', 'Project structure done. Blocked by Cloud HLD.', 'Resolve Cloud HLD Blocker'),
        'AC-70': ('Implemented', 'EHR Sync jobs monitoring present.', 'Update Jira Status (Done/QA)'),
        'AC-72': ('Missing', 'Token invalidation missing.', 'Implement Token Handling'),
        'AC-74': ('Partial', 'Basic infra code only.', 'Complete Cloud Setup'),
        'AC-76': ('Implemented', 'Security logging present.', 'Move to QA'),
        'AC-78': ('Missing', 'RM Contact endpoints missing.', 'Implement RM Contact APIs'),
        'AC-80': ('Implemented', 'Soft delete mixins present.', 'Move to QA'),
        'AC-82': ('Implemented', 'Email/Username login logic present.', 'Move to QA'),
        'AC-84': ('Implemented', 'Sub-admin logic present.', 'Move to QA'),
        'AW-9':  ('Implemented', 'Login API present.', 'Move to QA'),
        'AW-11': ('Implemented', 'Forgot password present.', 'Move to QA'),
        'AW-13': ('Implemented', 'Change password present.', 'Move to QA'),
    }

    fieldnames = ['Ticket', 'Summary', 'Jira Status', 'Eng Status', 'Remarks', 'Gaps/Misalignment', 'Action to be Taken']

    if os.path.exists(JIRA_CSV_PATH):
        with open(JIRA_CSV_PATH, 'r', encoding='utf-8') as infile, \
             open(OUTPUT_CSV_PATH, 'w', encoding='utf-8', newline='') as outfile:
            
            reader = csv.DictReader(infile)
            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for row in reader:
                key = row.get('Issue key')
                summary = row.get('Summary', '')
                jira_status = row.get('Status', '')
                
                if key in kb:
                    eng_status, remarks, action = kb[key]
                    
                    gap = ""
                    # Gap Analysis
                    if jira_status == "To Do" and eng_status == "Implemented":
                        gap = "Jira Lagging (Code Ready)"
                    elif (jira_status == "In Progress" or jira_status == "Needs QA") and eng_status == "Missing":
                        gap = "Vaporware (Ticket Active, No Code)"
                    elif eng_status == "Missing" and jira_status == "To Do":
                        gap = "None (Backlog)"
                    elif eng_status == "Implemented" and jira_status in ["In Progress", "Needs QA", "Ready to Deploy"]:
                         gap = "None (Aligned)"
                    
                    writer.writerow({
                        'Ticket': key,
                        'Summary': summary,
                        'Jira Status': jira_status,
                        'Eng Status': eng_status,
                        'Remarks': remarks,
                        'Gaps/Misalignment': gap,
                        'Action to be Taken': action
                    })
    
    print(f"Report exported to {OUTPUT_CSV_PATH}")

if __name__ == "__main__":
    generate_csv_report()
