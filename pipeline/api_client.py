import requests
response = requests.get("https://fakestoreapi.com")
print(response.status_code)