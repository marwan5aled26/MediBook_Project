# MediBook-7 — Clinic Appointment System

**Course:** IS434 – Service-Oriented Architecture  
**Team:** 7  
**Repository:** https://github.com/marwan5aled26/MediBook_Project

MediBook is a clinic appointment and billing system built with a Java JSP/Servlet web application and five independent Python Flask microservices. The web application provides the user interface, while the services communicate through REST APIs using JSON. Each service owns its own database tables and accesses other services only through their APIs.

---

## 1. Team Members

| Student ID | Name |
|---|---|
| 20230383 | Marwan Khaled Sayed |
| 20230483 | Youssef Ayman Bauomi |
| 20230496 | Youssef Ramadan Fathy |
| 20230511 | Youssef Mohamed Mohamed |
| 20231187 | Nada Shaaban Abdelrahman |
| 20240833 | Yasmine Mohamed Maher |

---

## 1.1 Team Parameters (Team T = 7)

| Parameter | Value |
|---|---|
| Clinic name | MediBook-7 |
| Booking fee (never covered by insurance) | 20 + 7 = **27.00 EGP** |
| Loyalty threshold (completed visits) | 3 + (7 mod 3) = **4** |
| Loyalty discount | 10% of the consultation fee |

`T = 7` is defined once in each service's `config.py` and in `webapp/src/main/resources/config.properties`.

**Technical approach:** the official approach of the project document: `mysql-connector-python` with hand-written parameterized SQL. We do **not** use the optional Lab 08 tools (SQLAlchemy / Flask-Migrate / Flask-RESTful).

## 1.2 Who Owns What

| Phase | Part | Owner |
|---|---|---|
| 1 | Database (schema + sample data) | Marwan Khaled Sayed |
| 1 | Doctor & Schedule Service | Youssef Ayman Bauomi |
| 1 | Patient Service | Yasmine Mohamed Maher |
| 1 | `/health` + error handling | Youssef Mohamed Mohamed |
| 1 | JSP frontend (register, login, index, slots) | Nada Shaaban Abdelrahman |
| 2 | Appointment Service (book + GET) | Youssef Ramadan Fathy |
| 2 | Notification Service | Yasmine Mohamed Maher |
| 2 | Postman collection (all services) | Youssef Ayman Bauomi |
| 2 | JSP: `book.jsp` | Nada Shaaban Abdelrahman |
| 2 | JSP: `confirmation.jsp` | Marwan Khaled Sayed |
| 2 | Billing Service | Marwan Khaled Sayed |
| 3 | Compensation + Error 503 in book | Yasmine Mohamed Maher |
| 3 | Cancel & complete in Appointment Service | Youssef Ramadan Fathy |
| 3 | Patient `GET /{id}/appointments` + Appointment `GET ?doctor_id=&date=` | Youssef Mohamed Mohamed |
| 3 | `my-appointments.jsp`, `MyAppointmentsServlet`, `CancelServlet` | Nada Shaaban Abdelrahman |
| 3 | `doctor.jsp`, `DoctorDashboardServlet` (F1), `error.jsp` | Marwan Khaled Sayed |
| 3 | README, F2 reschedule, full test | Youssef Ayman Bauomi |

The commit history shows who built what.

---

## 2. Architecture

| Component | Technology | Port | Main responsibility |
|---|---|---:|---|
| Web application | Java JSP, Jakarta Servlets, Tomcat | 8080 | User interface and API gateway |
| Appointment Service | Python, Flask | 5001 | Booking and appointment lifecycle |
| Doctor & Schedule Service | Python, Flask, MySQL | 5002 | Doctors, slots, reservation and release |
| Billing Service | Python, Flask, MySQL | 5003 | Insurance plans, quotes and invoices |
| Patient Service | Python, Flask, MySQL | 5004 | Registration, login, profiles and patient appointments |
| Notification Service | Python, Flask, MySQL | 5005 | EMAIL/SMS message generation and logging |
| Database | MySQL / MariaDB | 3306 | `clinic_system` |

### Service communication

- The web application calls the Flask services through HTTP REST APIs.
- Appointment coordinates booking with Doctor & Schedule, Patient, Billing and Notification.
- Patient retrieves appointment data through the Appointment Service.
- Billing obtains the required patient and doctor information through their APIs.
- Notification obtains appointment, patient, doctor, slot and billing information through the corresponding APIs.
- A service must not query another service's tables directly.

### Database ownership

| Service | Tables owned |
|---|---|
| Doctor & Schedule | `doctors`, `slots` |
| Patient | `patients` |
| Appointment | `appointments` |
| Billing | `insurance_plans`, `invoices` |
| Notification | `notification_log` |

---

## 3. Implemented Functionality

### Doctor & Schedule Service

- List doctors and retrieve a doctor by ID.
- List a doctor's slots.
- Retrieve a slot by ID.
- Reserve an available slot.
- Release a booked slot.
- Reservation uses a database update to prevent the same slot from being booked twice.

### Patient Service

- Register a patient.
- Log in and validate credentials.
- Retrieve a patient profile.
- Update completed visits.
- Retrieve a patient's appointments by calling the Appointment Service.
- Passwords are stored as hashes and are not returned in API responses.

### Billing Service

- Retrieve an insurance plan.
- Calculate a booking quote.
- Create an invoice.
- Retrieve an invoice by appointment ID.
- Cancel an invoice.
- Apply the project's booking fee, loyalty discount and insurance rules.

### Appointment Service

- Book an appointment.
- Retrieve an appointment by ID.
- List appointments by patient ID.
- List a doctor's appointments for a specified date.
- Cancel a confirmed appointment.
- Mark a confirmed appointment as completed.
- Reschedule a confirmed appointment (optional bonus feature).

### Notification Service

- Generate EMAIL and SMS notification content.
- Log both messages in `notification_log`.
- Support the notification types `CONFIRMED`, `CANCELLED`, `COMPLETED` and `RESCHEDULED`.
- Messages are currently printed to the service console; no external email or SMS provider is configured.

### Web Application

The JSP/Servlet application includes:

- Patient registration, login and logout.
- Doctor browsing and slot browsing.
- Appointment booking and confirmation.
- My Appointments page.
- Appointment cancellation.
- Error page and error handling.
- Doctor dashboard (F1) to view appointments by doctor and date and mark appointments completed.
- Rescheduling page (F2 bonus) for a patient's own confirmed appointment.

---

## 4. API Endpoints

All service endpoints return JSON unless otherwise noted.

### Appointment Service — `http://localhost:5001`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/appointments/book` | Book an appointment |
| GET | `/api/appointments/{appointment_id}` | Retrieve an appointment |
| GET | `/api/appointments?patient_id={id}` | List a patient's appointments |
| GET | `/api/appointments?doctor_id={id}&date=YYYY-MM-DD` | Doctor dashboard appointments |
| PUT | `/api/appointments/{appointment_id}/cancel` | Cancel an appointment |
| PUT | `/api/appointments/{appointment_id}/complete` | Complete an appointment |
| PUT | `/api/appointments/{appointment_id}/reschedule` | Reschedule an appointment |

**Rescheduling rules:** the appointment must be `CONFIRMED`; the new slot must exist, be available and belong to the same doctor. The request body is JSON:

```json
{
  "new_slot_id": 3
}
```

The new slot is reserved before the appointment is updated. The previous slot is then released. The existing appointment is updated; a new appointment is not created.

### Doctor & Schedule Service — `http://localhost:5002`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/doctors` | List doctors |
| GET | `/api/doctors/{doctor_id}` | Retrieve a doctor |
| GET | `/api/doctors/{doctor_id}/slots` | List a doctor's slots |
| GET | `/api/slots/{slot_id}` | Retrieve a slot |
| PUT | `/api/slots/{slot_id}/reserve` | Reserve a slot |
| PUT | `/api/slots/{slot_id}/release` | Release a slot |

### Billing Service — `http://localhost:5003`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/billing/plans/{plan_code}` | Retrieve an insurance plan |
| POST | `/api/billing/quote` | Calculate a quote |
| POST | `/api/billing/invoices` | Create an invoice |
| GET | `/api/billing/invoices/{appointment_id}` | Retrieve an invoice |
| PUT | `/api/billing/invoices/{appointment_id}/cancel` | Cancel an invoice |

### Patient Service — `http://localhost:5004`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/patients/register` | Register a patient |
| POST | `/api/patients/login` | Authenticate a patient |
| GET | `/api/patients/{patient_id}` | Retrieve a patient profile |
| PUT | `/api/patients/{patient_id}/visits` | Increment completed visits |
| GET | `/api/patients/{patient_id}/appointments` | Retrieve patient details and appointments |

The current Flask route also accepts `POST` on the patient appointments path, but it executes the same retrieval handler. Use `GET` for the read operation.

### Notification Service — `http://localhost:5005`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/notifications/send` | Generate and log notifications |
| GET | `/api/notifications?patient_id={id}` | List a patient's notification logs |

---

## 5. Error Handling and Reliability

The services use a common JSON error structure:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Resource not found"
  }
}
```

Common HTTP status codes:

| Status | Meaning |
|---:|---|
| 200 | Request completed successfully |
| 201 | Resource created |
| 400 | Missing or invalid input |
| 401 | Invalid login credentials |
| 404 | Requested resource was not found |
| 409 | Conflict, such as an invalid appointment state or unavailable slot |
| 503 | A required service or database is unavailable |

Inter-service HTTP calls use timeouts where configured. Workflows that span multiple services may use compensation steps when a later operation fails. These operations do not share one distributed database transaction, so a service failure can still require checking the affected records and slot state.

---

## 6. Requirements

Install the following software:

| Software | Version / Notes |
|---|---|
| Python | 3.8 or newer |
| MySQL or MariaDB | MySQL 8.0 or compatible MariaDB |
| Java JDK | 17 or newer |
| Apache Tomcat | 10.1.x (Jakarta Servlet 6) |
| Apache NetBeans or another Maven-compatible IDE | Used to open and run the web application |
| Maven | Used to build the JSP web application; NetBeans includes Maven |
| Postman | Used to test the REST APIs |

Python dependencies are listed in each service's `requirements.txt`. Maven downloads the Java dependencies defined in `webapp/pom.xml`.

---

## 7. Installation and Configuration (Windows)

### 7.1 Clone the repository

```powershell
git clone https://github.com/marwan5aled26/MediBook_Project.git
cd MediBook_Project
```

### 7.2 Create the database

Start MySQL or MariaDB, then run the SQL files from the repository root in this order:

```powershell
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
```

Alternatively, import `database/schema.sql` and then `database/sample_data.sql` using phpMyAdmin or MySQL Workbench.

The schema creates the `clinic_system` database and the `clinic_user` account used by the services. Check the database credentials in the service environment files and make sure they match your local database setup.

### 7.3 Configure the Python services

Create and activate a virtual environment from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt instead:

```cmd
.venv\Scripts\activate
```

Install the requirements for all five services:

```powershell
pip install -r services/appointment/requirements.txt
pip install -r services/doctor/requirements.txt
pip install -r services/billing/requirements.txt
pip install -r services/patient/requirements.txt
pip install -r services/notification/requirements.txt
```

Each service has its own `.env` file in its service directory. Configure the following values in each service's `.env` file to match your local database:

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=clinic_system
DB_USER=clinic_user
DB_PASSWORD=YOUR_LOCAL_DATABASE_PASSWORD
```

Do not commit real passwords or other secrets to GitHub. If the credentials in your local files differ from the example above, use the credentials configured for your own database.

### 7.4 Configure the web application

Open:

`webapp/src/main/resources/config.properties`

The default service URLs are:

```properties
team.number=7
clinic.name=MediBook-7

appointment.url=http://localhost:5001
doctor.url=http://localhost:5002
billing.url=http://localhost:5003
patient.url=http://localhost:5004
notification.url=http://localhost:5005
```

Keep these URLs consistent with the ports on which the Flask services are running.

---

## 8. Running the System

### 8.1 Start MySQL / MariaDB

Make sure the database server is running and the `clinic_system` database has been imported.

### 8.2 Start the five Flask services

Open five terminals. In each terminal, navigate to the relevant service directory, activate the shared virtual environment, and run `app.py`.

Example for Appointment Service:

```powershell
cd path\to\MediBook_Project
.\.venv\Scripts\Activate.ps1
cd services\appointment
python app.py
```

Repeat with the corresponding folder:

| Service | Folder | Port |
|---|---|---:|
| Appointment | `services/appointment` | 5001 |
| Doctor & Schedule | `services/doctor` | 5002 |
| Billing | `services/billing` | 5003 |
| Patient | `services/patient` | 5004 |
| Notification | `services/notification` | 5005 |

Run each service from its own folder so that its local `.env` file is loaded.

Start Doctor & Schedule and Billing before testing workflows that depend on them. Start all five services for full application functionality.

### 8.3 Check service health

Open these URLs in a browser or send GET requests from Postman:

- http://localhost:5001/health
- http://localhost:5002/health
- http://localhost:5003/health
- http://localhost:5004/health
- http://localhost:5005/health

Each service should return a JSON response indicating that its status is `UP`.

### 8.4 Run the JSP web application

1. Install JDK 17+ and Apache Tomcat 10.1.x.
2. Open NetBeans.
3. Select **File → Open Project** and choose the `webapp` directory containing `pom.xml`.
4. Configure the project to run on Apache Tomcat 10.1.x.
5. Build and run the project.
6. Open:

   http://localhost:8080/webapp/login

The exact context path may differ if it is changed in the IDE or server configuration.

---

## 9. Postman Testing

The Postman collection is stored in:

`postman/medibook-7.postman_collection.json`

Import this file into Postman. Base URLs and test ids are collection variables (defaults: `127.0.0.1:5001-5005`). Run the collection **in order** with the Collection Runner on a freshly seeded database; the register request creates a unique patient and the booking requests chain the ids through variables. Re-run `database/sample_data.sql` before a second full run.

Recommended testing order:

1. Check `/health` on all five services.
2. Test Doctor & Schedule endpoints and confirm that available slots can be retrieved.
3. Register a patient and test login/profile retrieval.
4. Test Billing plans and quote/invoice operations.
5. Book an appointment.
6. Retrieve the appointment and the patient's appointment list.
7. Test notifications and confirm that EMAIL/SMS log entries are created.
8. Test cancellation and completion using separate confirmed appointments.
9. Test the doctor dashboard query using a valid doctor ID and date.
10. Test rescheduling using a confirmed appointment and an available slot belonging to the same doctor.

**Important:** Do not run all requests blindly as a single sequence. Booking, cancellation, completion and rescheduling change database state. Use valid test IDs and follow the required order. The 503 scenarios require intentionally stopping the relevant dependent service; restore it immediately after the test.

---

## 10. Project Structure

```text
MediBook_Project/
├── README.md
├── database/
│   ├── schema.sql
│   └── sample_data.sql
├── postman/
│   └── medibook-7.postman_collection.json
├── services/
│   ├── appointment/
│   │   ├── app.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── requirements.txt
│   │   └── .env
│   ├── doctor/
│   ├── billing/
│   ├── patient/
│   └── notification/
└── webapp/
    ├── pom.xml
    └── src/main/
        ├── java/medibook/
        ├── resources/config.properties
        └── webapp/
            ├── css/
            └── JSP pages
```

---

## 11. Project Status

The repository contains the implementation for the three project phases:

- **Phase 1 — Foundations:** database, Doctor & Schedule Service, Patient Service, health checks and initial JSP pages.
- **Phase 2 — Booking:** appointment booking and retrieval, billing workflows, notifications and booking-related JSP pages.
- **Phase 3 — Full System:** appointment cancellation and completion, compensation/error handling, patient appointment aggregation, the F1 doctor dashboard and related JSP pages.
- **Optional F2 Bonus:** appointment rescheduling through the backend and JSP flow.

### Known limitations

- If the Doctor service is down at the moment the old slot is released during a reschedule, the old slot can stay `BOOKED` (the response then contains `"old_slot_released": false`). There is no automatic retry.
- Cross-service operations are not one distributed transaction; compensation steps reduce, but cannot remove, inconsistent states after a crash.
- Notifications are simulated: EMAIL and SMS are printed to the Notification service console and logged in `notification_log`.

### Full test checklist (run before the demo)

1. Register 3 patients (no insurance, BASIC, GOLD) and log in with each.
2. Book an appointment: check the invoice (`booking_fee` = 27.00), the 2 `notification_log` rows, and the EMAIL/SMS in the console.
3. Cancel it, then book the same slot again (must succeed).
4. Reschedule to another slot of the same doctor; try an already booked slot (409) and another doctor's slot (400).
5. Complete 4 visits for one patient and confirm the 10% loyalty discount appears on the next quote.
6. Stop Billing, then Doctor, and confirm clean `503 SERVICE_UNAVAILABLE` JSON (no HTML, no stack trace) and that no slot stays `BOOKED` without an appointment.
