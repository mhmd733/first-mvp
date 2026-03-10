import requests
import json
import time

BASE_URL = 'http://localhost:8000/api'

def log_step(msg):
    print(f"\n[{time.strftime('%H:%M:%S')}] ---> {msg}")

def print_response(response):
    try:
        print(json.dumps(response.json(), indent=2))
    except Exception:
        print(response.status_code, response.text)

def main():
    log_step("1. Registering Sender")
    resp = requests.post(f"{BASE_URL}/auth/register/", json={
        "username": "sender_1",
        "email": "sender@hawala.com",
        "password": "strongpassword123",
        "role": "SENDER"
    })
    print_response(resp)

    log_step("2. Registering Middleman")
    resp = requests.post(f"{BASE_URL}/auth/register/", json={
        "username": "middleman_1",
        "email": "agent@hawala.com",
        "password": "strongpassword123",
        "role": "MIDDLEMAN"
    })
    print_response(resp)

    log_step("3. Logging in Sender")
    sender_login = requests.post(f"{BASE_URL}/auth/token/", json={
        "username": "sender_1",
        "password": "strongpassword123"
    })
    sender_token = sender_login.json()['access']
    sender_headers = {"Authorization": f"Bearer {sender_token}"}
    
    log_step("4. Logging in Middleman")
    agent_login = requests.post(f"{BASE_URL}/auth/token/", json={
        "username": "middleman_1",
        "password": "strongpassword123"
    })
    agent_token = agent_login.json()['access']
    agent_headers = {"Authorization": f"Bearer {agent_token}"}

    log_step("5. Sender creates a transfer request")
    transfer_req = requests.post(f"{BASE_URL}/transfers/", headers=sender_headers, json={
        "amount": "500.00",
        "currency": "USD",
        "destination_country": "Somalia",
        "receiver_bank_details": {"bank": "Dahabshiil", "account": "123456789", "name": "Ali Farah"}
    })
    print_response(transfer_req)
    transfer_id = transfer_req.json().get('id', None)
    
    if not transfer_id:
        print("Failed to create transfer")
        return

    log_step("6. Sender MOCK FUNDS the transfer (Platform Escrow)")
    fund_req = requests.post(f"{BASE_URL}/transfers/{transfer_id}/mock-fund/", headers=sender_headers)
    print_response(fund_req)

    log_step("7. Middleman checks available jobs")
    available_jobs = requests.get(f"{BASE_URL}/transfers/available/", headers=agent_headers)
    print_response(available_jobs)

    log_step("8. Middleman accepts the job")
    accept_req = requests.post(f"{BASE_URL}/transfers/{transfer_id}/accept/", headers=agent_headers)
    print_response(accept_req)
    
    log_step("9. Sender confirms receiver got the money (Releases Escrow)")
    confirm_req = requests.post(f"{BASE_URL}/transfers/{transfer_id}/confirm-receipt/", headers=sender_headers)
    print_response(confirm_req)

    log_step("10. Fetch Final Transaction Status (Sender)")
    final_status = requests.get(f"{BASE_URL}/transfers/{transfer_id}/", headers=sender_headers)
    print_response(final_status)

if __name__ == '__main__':
    main()
