# NagrIQ Backend API

Digital Governance Platform Backend for Indian Government Schemes

## Overview

NagrIQ is a platform that helps citizens discover and apply for government schemes tailored to their eligibility. The backend provides:

- **User Authentication** - OTP-based verification (SMS)
- **Scheme Matching** - AI-powered eligibility checking
- **Application Management** - Track scheme applications
- **DigiLocker Integration** - Auto-fill forms with Aadhar & land records
- **Eligibility Calculator** - Multi-factor eligibility assessment

## Tech Stack

- **Framework**: FastAPI (Python)
- **Database**: SQLite (SQLAlchemy ORM)
- **Authentication**: OTP-based
- **API Style**: REST

## Project Structure

```
backend/
├── app/
│   ├── models/          # Database models (SQLAlchemy)
│   ├── routes/          # API endpoints
│   ├── schemas/         # Pydantic request/response schemas
│   ├── services/        # Business logic
│   ├── database.py      # Database configuration
│   └── main.py          # FastAPI app initialization
├── requirements.txt     # Python dependencies
├── seed_schemes.py      # Database seeding script
└── run.bat             # Windows startup script
```

## Installation

### Prerequisites

- Python 3.8+
- pip

### Setup Steps

1. **Navigate to backend directory**:
   ```bash
   cd "backend"
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create database and seed schemes**:
   ```bash
   python seed_schemes.py
   ```

4. **Start the server**:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 5000
   ```

   Or use the run script:
   ```bash
   # Windows
   run.bat
   
   # Linux/Mac
   bash run.sh
   ```

The API will be available at `http://localhost:5000`

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:5000/docs
- **ReDoc**: http://localhost:5000/redoc

## Main Endpoints

### Authentication
- `POST /api/auth/send-otp` - Send OTP to phone number
- `POST /api/auth/verify-otp` - Verify OTP and authenticate

### Users
- `POST /api/users/register` - Register new user
- `GET /api/users/profile/{user_id}` - Get user profile
- `PUT /api/users/profile/{user_id}` - Update user profile
- `GET /api/users/by-phone/{phone_number}` - Get user by phone

### Schemes
- `GET /api/schemes/` - List all schemes
- `GET /api/schemes/{scheme_id}` - Get scheme details
- `POST /api/schemes/check-eligibility/{scheme_id}` - Check eligibility for a scheme
- `GET /api/schemes/match/user/{user_id}` - Get matching schemes for user
- `POST /api/schemes/apply/{scheme_id}` - Apply for a scheme

### DigiLocker Integration
- `POST /api/digilocker/link-aadhar` - Link Aadhar and fetch data
- `GET /api/digilocker/aadhar-data/{user_id}` - Get stored Aadhar data
- `GET /api/digilocker/mock-aadhar/{aadhar_number}` - Get mock Aadhar data
- `GET /api/digilocker/mock-land-records/{aadhar_number}` - Get mock land records

## Database Schema

### Users
Stores citizen information with eligibility parameters

### Schemes
Contains government schemes with eligibility criteria:
- Income limits
- State eligibility
- Caste categories
- Gender requirements
- Age requirements

### OTPRecords
Manages OTP generation and verification

### SchemeApplications
Tracks user applications to schemes

### DigiLockerRecords
Stores auto-filled data from DigiLocker (Aadhar + Land Records)

## Features

### Eligibility Checking
The system calculates eligibility as a percentage (0-100) based on:
- State matching (20%)
- Income criteria (30%)
- Caste eligibility (20%)
- Gender eligibility (15%)
- Age eligibility (15%)

### Scheme Matching
Users get a ranked list of schemes matching their profile:
- All schemes with ≥50% match are shown
- Sorted by eligibility score
- Includes matching reasons and failed criteria

### DigiLocker Integration (Mock)
Simulates DigiLocker API:
- Fetches Aadhar details
- Retrieves land records
- Auto-fills 85% of application forms in ~8 seconds

### OTP Authentication
SMS-based authentication system:
- 6-digit OTP generation
- 10-minute expiration
- Rate limiting (max 5 attempts)
- Phone number validation

## Configuration

### Environment Variables

Create a `.env` file in the backend directory:

```env
DATABASE_URL=sqlite:///./nagriq.db
API_PORT=5000
DEBUG=True
```

## Sample Data

The seed script loads 8 popular government schemes:
1. PM Kisan Samman Nidhi
2. Pradhan Mantri Fasal Bima Yojana (PMFBY)
3. Kisan Credit Card (KCC)
4. Pradhan Mantri Ujjwala Yojana
5. Pradhan Mantri Awas Yojana
6. Sukanya Samriddhi Yojana
7. National Senior Care Scheme
8. Pradhan Mantri Shram Yogi Maandhan

## Testing

### Send OTP
```bash
curl -X POST "http://localhost:5000/api/auth/send-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "9876543210"}'
```

### Verify OTP
```bash
curl -X POST "http://localhost:5000/api/auth/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "9876543210", "otp": "123456"}'
```

### List Schemes
```bash
curl "http://localhost:5000/api/schemes/"
```

### Check Eligibility
```bash
curl -X POST "http://localhost:5000/api/schemes/check-eligibility/1?annual_income=300000&state=Karnataka&gender=Male&age=35"
```

### Link Aadhar
```bash
curl -X POST "http://localhost:5000/api/digilocker/link-aadhar?aadhar_number=123456789012&user_id=1"
```

## Error Handling

API returns appropriate HTTP status codes:
- `200` - Success
- `201` - Created
- `400` - Bad Request
- `404` - Not Found  
- `409` - Conflict (duplicate)
- `500` - Server Error

## Future Enhancements

- [ ] Real SMS integration (Twilio/AWS SNS)
- [ ] Real DigiLocker API integration
- [ ] Payment gateway integration
- [ ] Email notifications
- [ ] Multi-language support
- [ ] Machine learning for better eligibility prediction
- [ ] Admin dashboard
- [ ] Advanced search filters

## Contributing

Follow these guidelines:
1. Create feature branches
2. Add tests for new features
3. Update documentation
4. Submit pull requests

## License

MIT License

## Support

For issues or questions:
- Email: support@nagriq.in
- GitHub: [NagrIQ Repository]

---

**Note**: This is a mock/prototype backend. For production:
- Replace SMS service with real provider
- Implement real DigiLocker API
- Add comprehensive error handling
- Implement proper authentication
- Add database backups
- Set up monitoring and logging
