import requests
import time
import json

BASE_URL = "http://127.0.0.1:8000/api/v1"
API_KEY = "scriptgenius-local-dev-key"
HEADERS = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

def test_ingest():
    url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    print(f"Submitting URL: {url}")
    
    resp = requests.post(
        f"{BASE_URL}/youtube/ingest",
        json={"urls": [url], "auto_promote": False},
        headers=HEADERS
    )
    
    if resp.status_code != 202:
        print(f"Error submitting: {resp.status_code} - {resp.text}")
        return
    
    job_id = resp.json()["jobs"][0]["job_id"]
    print(f"Job created: {job_id}")
    
    # Poll for status
    for _ in range(30):
        time.sleep(2)
        status_resp = requests.get(f"{BASE_URL}/youtube/jobs/{job_id}", headers=HEADERS)
        job = status_resp.json()
        print(f"Status: {job['status']} | Progress: {job['progress']}%")
        
        if job['status'] in ['done', 'failed']:
            print(f"Final Result: {json.dumps(job, indent=2)}")
            break
    else:
        print("Polling timed out.")

if __name__ == "__main__":
    test_ingest()
