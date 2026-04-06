# NagrIQ API Request Examples

## Prerequisites

Backend running at: `http://localhost:5000`

---

## 1. Authentication Flow

### 1.1 Send OTP
```bash
curl -X POST "http://localhost:5000/api/auth/send-otp" \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "9876543210"
  }'
```

**Response**:
```json
{
  "success": true,
  "message": "OTP sent to 9876543210",
  "otp": "123456",
  "expires_in_minutes": 10
}
```

### 1.2 Verify OTP
```bash
curl -X POST "http://localhost:5000/api/auth/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "9876543210",
    "otp": "123456"
  }'
```

**Response**:
```json
{
  "success": true,
  "message": "OTP verified successfully",
  "user_id": 1
}
```

---

## 2. User Management

### 2.1 Register User
```bash
curl -X POST "http://localhost:5000/api/users/register" \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "9876543210",
    "name": "Rajesh Kumar",
    "state": "Karnataka",
    "district": "Bangalore Rural",
    "annual_income": 300000,
    "caste_category": "OBC",
    "gender": "Male",
    "dob": "1990-05-15"
  }'
```

**Response**:
```json
{
  "id": 1,
  "phone_number": "9876543210",
  "name": "Rajesh Kumar",
  "state": "Karnataka",
  "district": "Bangalore Rural",
  "annual_income": 300000,
  "caste_category": "OBC",
  "gender": "Male",
  "dob": "1990-05-15",
  "is_verified": false,
  "created_at": "2024-04-06T10:30:00"
}
```

### 2.2 Get User Profile
```bash
curl -X GET "http://localhost:5000/api/users/profile/1"
```

### 2.3 Update User Profile
```bash
curl -X PUT "http://localhost:5000/api/users/profile/1" \
  -H "Content-Type: application/json" \
  -d '{
    "annual_income": 350000,
    "email": "rajesh@example.com"
  }'
```

### 2.4 Get User by Phone
```bash
curl -X GET "http://localhost:5000/api/users/by-phone/9876543210"
```

---

## 3. Schemes

### 3.1 List All Schemes
```bash
curl -X GET "http://localhost:5000/api/schemes/"
```

**Response**:
```json
[
  {
    "id": 1,
    "name": "PM Kisan Samman Nidhi",
    "code": "PM_KISAN",
    "description": "Direct income support scheme...",
    "ministry": "Ministry of Agriculture & Farmers Welfare",
    "min_income": 0,
    "max_income": 500000,
    "required_documents": ["Aadhar", "Land Records", "Bank Account"],
    "benefits": "₹6000 per year"
  }
]
```

### 3.2 Get Scheme Details
```bash
curl -X GET "http://localhost:5000/api/schemes/1"
```

### 3.3 Search Scheme by Code
```bash
curl -X GET "http://localhost:5000/api/schemes/search/by-code/PM_KISAN"
```

### 3.4 Check Eligibility for a Scheme
```bash
curl -X POST "http://localhost:5000/api/schemes/check-eligibility/1" \
  -G \
  --data-urlencode "annual_income=300000" \
  --data-urlencode "state=Karnataka" \
  --data-urlencode "caste_category=OBC" \
  --data-urlencode "gender=Male" \
  --data-urlencode "age=33"
```

**Response**:
```json
{
  "is_eligible": true,
  "eligibility_score": 95.5,
  "matching_reasons": [
    "State Karnataka is eligible",
    "Annual income 300000 is within range",
    "Caste category OBC is eligible",
    "Gender Male is eligible",
    "Age 33 is within range"
  ],
  "failed_criteria": []
}
```

### 3.5 Get Matching Schemes for User
```bash
curl -X GET "http://localhost:5000/api/schemes/match/user/1"
```

**Response**:
```json
[
  {
    "scheme_id": 1,
    "name": "PM Kisan Samman Nidhi",
    "code": "PM_KISAN",
    "eligibility_score": 95.5,
    "is_eligible": true,
    "reasons": [
      "State Karnataka is eligible",
      "Annual income 300000 is within range"
    ],
    "ministry": "Ministry of Agriculture & Farmers Welfare",
    "benefits": "₹6000 per year"
  },
  {
    "scheme_id": 2,
    "name": "Kisan Credit Card",
    "code": "KCC",
    "eligibility_score": 85.0,
    "is_eligible": true,
    "reasons": [
      "State Karnataka is eligible",
      "Annual income 300000 is within range"
    ],
    "ministry": "Ministry of Finance",
    "benefits": "Credit up to ₹3 lakhs"
  }
]
```

### 3.6 Apply for a Scheme
```bash
curl -X POST "http://localhost:5000/api/schemes/apply/1" \
  -G \
  --data-urlencode "user_id=1" \
  -H "Content-Type: application/json" \
  -d '{
    "form_data": {
      "bank_account": "1234567890123456",
      "ifsc_code": "SBIN0001234",
      "account_holder": "Rajesh Kumar"
    }
  }'
```

**Response**:
```json
{
  "success": true,
  "application_id": 5,
  "message": "Application submitted for PM Kisan Samman Nidhi",
  "eligibility_score": 95.5,
  "is_eligible": true,
  "status": "submitted"
}
```

---

## 4. DigiLocker Integration

### 4.1 Link Aadhar and Fetch Data
```bash
curl -X POST "http://localhost:5000/api/digilocker/link-aadhar" \
  -G \
  --data-urlencode "aadhar_number=123456789012" \
  --data-urlencode "user_id=1"
```

**Response**:
```json
{
  "success": true,
  "message": "Aadhar linked successfully",
  "prefilled_data": {
    "aadhar_number": "123456789012",
    "name": "Citizen_9012",
    "dob": "1990-05-15",
    "gender": "Male",
    "address": {
      "street": "123 Main Street",
      "city": "Bangalore",
      "state": "Karnataka",
      "pincode": "560001"
    },
    "email": "citizen_9012@example.com",
    "phone_number": "987659012"
  },
  "land_records": {
    "aadhar_number": "123456789012",
    "properties": [
      {
        "property_id": "LAND_789012",
        "type": "Agricultural Land",
        "survey_number": "123",
        "district": "Bangalore Rural",
        "state": "Karnataka",
        "area_in_hectares": 2.5,
        "ownership_percentage": 100,
        "is_irrigated": true
      }
    ],
    "total_land_area": 2.5,
    "is_landless": false
  },
  "prefill_percentage": 85,
  "fields_prefilled": [
    "name", "date_of_birth", "gender", "address",
    "email", "phone_number", "land_details"
  ],
  "fill_time_seconds": 8
}
```

### 4.2 Get Stored Aadhar Data
```bash
curl -X GET "http://localhost:5000/api/digilocker/aadhar-data/1"
```

### 4.3 Get Mock Aadhar Data (Test)
```bash
curl -X GET "http://localhost:5000/api/digilocker/mock-aadhar/123456789012"
```

### 4.4 Get Mock Land Records (Test)
```bash
curl -X GET "http://localhost:5000/api/digilocker/mock-land-records/123456789012"
```

---

## 5. Health & Status

### Health Check
```bash
curl -X GET "http://localhost:5000/health"
```

**Response**:
```json
{
  "status": "healthy",
  "service": "NagrIQ API"
}
```

### API Root
```bash
curl -X GET "http://localhost:5000/"
```

---

## Common Use Cases

### Complete Flow: From User to Scheme Application

```bash
# 1. Send OTP
curl -X POST "http://localhost:5000/api/auth/send-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "9876543210"}'

# 2. Verify OTP
curl -X POST "http://localhost:5000/api/auth/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "9876543210", "otp": "123456"}'

# 3. Register User
curl -X POST "http://localhost:5000/api/users/register" \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "9876543210",
    "name": "Rajesh Kumar",
    "state": "Karnataka",
    "district": "Bangalore Rural",
    "annual_income": 300000,
    "caste_category": "OBC",
    "gender": "Male",
    "dob": "1990-05-15"
  }'

# 4. Get Matching Schemes (assuming user_id=1)
curl -X GET "http://localhost:5000/api/schemes/match/user/1"

# 5. Link Aadhar for DigiLocker
curl -X POST "http://localhost:5000/api/digilocker/link-aadhar" \
  -G \
  --data-urlencode "aadhar_number=123456789012" \
  --data-urlencode "user_id=1"

# 6. Apply for Scheme (scheme_id=1)
curl -X POST "http://localhost:5000/api/schemes/apply/1" \
  -G \
  --data-urlencode "user_id=1"
```

---

## Error Responses

### Invalid Phone Number
```json
{
  "detail": "Invalid phone number"
}
```

### User Not Found
```json
{
  "detail": "User not found"
}
```

### Invalid OTP
```json
{
  "success": false,
  "message": "Invalid OTP"
}
```

### OTP Expired
```json
{
  "success": false,
  "message": "OTP expired"
}
```

### Too Many Attempts
```json
{
  "success": false,
  "message": "Too many attempts. Please request a new OTP"
}
```

---

## Tips for Testing

1. **Use Postman or Insomnia**: Import the requests for easier testing
2. **Check Backend Console**: OTP is printed there for testing
3. **SQLite Viewer**: Use DB Browser to inspect `nagriq.db`
4. **API Documentation**: Visit http://localhost:5000/docs for interactive Swagger UI
5. **Test Edge Cases**: Try different income levels, states, castes

---

Generated: April 6, 2026
Version: 1.0
