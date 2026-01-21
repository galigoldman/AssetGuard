import sys
import datetime

def create_issue(description):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"- [{timestamp}] {description}\n"
    
    with open("ISSUES_LOG.md", "a") as f:
        f.write(log_entry)
    
    print(f"Issue logged: {log_entry.strip()}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python create_issue.py <issue_description>")
        sys.exit(1)
        
    issue_description = sys.argv[1]
    create_issue(issue_description)
