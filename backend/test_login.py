import httpx
import json

print("=== LOGIN TEST ===")
response = httpx.post(
    "http://127.0.0.1:8000/api/auth/login",
    json={"email": "alex12@gmail.com", "password": "Alex@123", "remember_me": False},
    headers={"Content-Type": "application/json", "Origin": "http://localhost:3000"},
    timeout=10
)

print(f"Status: {response.status_code}")
cookies = {}
for cookie_name, cookie_value in response.cookies.items():
    cookies[cookie_name] = cookie_value
print(f"Cookies set: {list(cookies.keys())}")

print()
print("=== /auth/me TEST (with cookies) ===")
me_resp = httpx.get(
    "http://127.0.0.1:8000/api/auth/me",
    headers={"Origin": "http://localhost:3000"},
    cookies=cookies,
    timeout=10
)
print(f"Status: {me_resp.status_code}")
if me_resp.status_code == 200:
    me_data = me_resp.json()
    user = me_data.get("user", {})
    print(f"User: {user.get(\"full_name\")} ({user.get(\"email\")})")
else:
    print(f"Error: {me_resp.text}")
