import requests
import json

r = requests.post('http://localhost:5000/generate_certificate', json={
    'vehicleId': 'TEST-001',
    'healthGrade': 'A',
    'riskLevel': 'LOW',
    'meanTtf': 8.5,
    'soh': 92,
    'confidence': 95,
    'voltageMean': 3.7,
    'voltageMax': 4.2,
    'voltageMin': 3.3,
    'voltageStd': 0.02,
    'currentMean': 2.5,
    'currentMax': 5.0,
    'currentMin': 0.5,
    'temperatureMean': 28,
    'temperatureMax': 35,
    'temperatureMin': 22,
    'inspector': 'Admin',
    'status': 'CERTIFIED'
})

print(f'Status: {r.status_code}')
print(f'Content-Type: {r.headers.get("content-type")}')
print(f'Content-Disposition: {r.headers.get("content-disposition")}')
print(f'Size: {len(r.content)} bytes')

if r.status_code != 200:
    print(f'Error body: {r.text[:500]}')
else:
    with open('test_output_cert.pdf', 'wb') as f:
        f.write(r.content)
    print('Saved to test_output_cert.pdf')
