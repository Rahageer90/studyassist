import requests
import time

# Test health
print("Testing health endpoint...")
response = requests.get("http://127.0.0.1:8001/health")
print(f"Health: {response.json()}")

# Upload dummy.docx
print("Uploading dummy.docx...")
with open("uploads/dummy.docx", "rb") as f:
    files = {"files": ("dummy.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    response = requests.post("http://127.0.0.1:8001/upload/", files=files)
    if response.status_code == 200:
        job_id = response.json()["job_id"]
        print(f"Upload successful, job_id: {job_id}")
    else:
        print(f"Upload failed: {response.text}")
        exit(1)

# Wait for processing
print("Waiting for document processing...")
time.sleep(10)  # Adjust as needed

# Check job status
response = requests.get(f"http://127.0.0.1:8001/jobs/{job_id}")
job_status = response.json()
print(f"Job status: {job_status}")

if job_status["status"] == "finished":
    # Generate slides
    print("Generating slides...")
    start_time = time.time()
    response = requests.post(f"http://127.0.0.1:8001/generate_slides/{job_id}")
    end_time = time.time()
    if response.status_code == 200:
        print(f"Slides generated in {end_time - start_time:.2f} seconds")
        print(f"Slides: {response.json()}")
    else:
        print(f"Slide generation failed: {response.text}")

    # Generate script
    print("Generating script...")
    start_time = time.time()
    response = requests.post(f"http://127.0.0.1:8001/generate_script/{job_id}")
    end_time = time.time()
    if response.status_code == 200:
        print(f"Script generated in {end_time - start_time:.2f} seconds")
        print(f"Script: {response.json()}")
    else:
        print(f"Script generation failed: {response.text}")
else:
    print(f"Job not finished: {job_status}")
