import requests
import json

BASE_URL = 'http://127.0.0.1:5001'

def print_response(title, response):
    print(f'\n=== {title} ===')
    print(f'Status: {response.status_code}')
    try:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    except:
        print(response.text)

print('=' * 60)
print('边界测试')
print('=' * 60)

print('\n--- 测试 1: 添加一个成员 ---')
response = requests.post(f'{BASE_URL}/members/', 
    json={'name': '独苗', 'contact': '13900139000'})
print_response('添加独苗', response)
member = response.json()
member_id = member['id']

print('\n--- 测试 2: 单人均摊账单 ---')
from datetime import date
today = date.today().isoformat()

form_data = {
    'payer_id': member_id,
    'amount': '100.00',
    'description': '单人测试账单',
    'category': 'other',
    'date': today,
    'split_type': 'even'
}
response = requests.post(f'{BASE_URL}/bills/', data=form_data)
print_response('添加单人账单', response)

print('\n--- 测试 3: 查看结算结果 ---')
response = requests.get(f'{BASE_URL}/settlement/balances?date_range=this_month')
print_response('成员余额', response)

response = requests.get(f'{BASE_URL}/settlement/transfers?date_range=this_month')
print_response('转账方案', response)

print('\n--- 测试 4: 删除账单 ---')
bills_response = requests.get(f'{BASE_URL}/bills/')
bills = bills_response.json()
if bills:
    bill_id = bills[0]['id']
    response = requests.delete(f'{BASE_URL}/bills/{bill_id}')
    print_response(f'删除账单 {bill_id}', response)

print('\n--- 测试 5: 删除成员 ---')
response = requests.delete(f'{BASE_URL}/members/{member_id}')
print_response(f'删除成员 {member_id}', response)

print('\n--- 测试 6: 确认删除后系统正常 ---')
response = requests.get(f'{BASE_URL}/members/')
print_response('成员列表', response)

response = requests.get(f'{BASE_URL}/settlement/balances?date_range=this_month')
print_response('结算（无成员）', response)

print('\n' + '=' * 60)
print('边界测试完成')
print('=' * 60)
