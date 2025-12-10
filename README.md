# HealthForecast AI

Enterprise Healthcare Intelligence Platform for forecasting hospital patient arrivals using ML/statistical models.

## Features

- **Multi-horizon Forecasting**: Predict patient arrivals 1-7 days ahead
- **Multiple ML Models**: ARIMA, SARIMAX, XGBoost, LSTM, ANN, Ensemble
- **Multi-target Forecasting**: Predict by clinical category (Respiratory, Cardiac, Trauma, etc.)
- **Data Integration**: Merge patient, weather, calendar, and reason-for-visit data
- **Feature Engineering**: Automated lag features, aggregated categories
- **Model Comparison**: Benchmarking and backtesting
- **Interactive Dashboard**: Real-time KPIs and visualizations

## Tech Stack

- **Backend**: Django 5.x, Django REST Framework
- **Frontend**: React 18, TypeScript, TailwindCSS
- **Database**: PostgreSQL
- **Cache**: Redis
- **Task Queue**: Celery
- **ML Libraries**: scikit-learn, statsmodels, XGBoost, TensorFlow/Keras

## Quick Start

### Using Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd Django

# Start all services
docker-compose up -d

# Create admin user
docker-compose exec web python manage.py createsuperuser
```

Access:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/api
- Admin: http://localhost:8000/admin

### Local Development

#### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start development server
python manage.py runserver
```

#### Start Celery Worker

```bash
celery -A config worker -l info
```

#### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env

# Start development server
npm start
```

## API Endpoints

### Authentication
- `POST /api/auth/login/` - Login
- `POST /api/auth/register/` - Register
- `POST /api/auth/logout/` - Logout
- `GET /api/auth/me/` - Current user

### Data Management
- `GET /api/data/datasets/` - List datasets
- `POST /api/data/datasets/upload/` - Upload dataset
- `POST /api/data/features/engineer/` - Feature engineering

### Models
- `GET /api/models/` - List models
- `POST /api/models/train/` - Train model
- `GET /api/models/train/{task_id}/status/` - Training status

### Forecasting
- `POST /api/forecast/generate/` - Generate forecasts
- `GET /api/forecast/latest/` - Latest forecasts
- `GET /api/forecast/cards/` - 7-day forecast cards

### Analytics
- `GET /api/analytics/eda/{dataset_id}/` - EDA analysis
- `GET /api/analytics/decomposition/` - Time series decomposition
- `GET /api/dashboard/summary/` - Dashboard KPIs

## Data Format

### Patient Arrivals (patient_data.csv)
```csv
datetime,Total_Arrivals
2023-01-01,145
2023-01-02,132
```

### Weather Data (weather_data.csv)
```csv
Date,Average_Temp,Max_Temp,Average_Wind,Total_Precipitation
2023-01-01,12.5,18.2,15.3,0.0
```

### Calendar Data (calendar_data.csv)
```csv
Date,day_of_week,is_weekend,Holiday
2023-01-01,6,1,1
```

### Reason for Visit (reason_data.csv)
```csv
Date,asthma,pneumonia,chest_pain,fracture
2023-01-01,12,5,8,15
```

## User Roles

- **Admin**: Full access - data upload, model training, all features
- **User**: Read-only dashboard and forecast viewing

## License

MIT License
