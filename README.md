# MediBook-7: Clinic Appointment System

**Course:** IS434 Service-Oriented Architecture, team programming project
**Team number (T):** 7
**Status:** Phase 1 completed. Backend functionality for booking, appointment management, billing, and notifications has been implemented. Rescheduling is implemented as an optional bonus. Full JSP–Backend integration testing is pending.

MediBook is a booking and billing system for a private clinic. It is split into one **Java JSP web application** (the user interface) and **five Python Flask microservices**. Each service owns its own tables and talks to the others only through REST APIs with JSON.

---

## 1. Team

| Student ID | Name |
|---|---|
| 20230383 | Marwan Khaled Sayed |
| 20230483 | Youssef Ayman Bauomi |
| 20230496 | Youssef Ramadan Fathy |
| 20230511 | Youssef Mohamed Mohamed |
| 20231187 | Nada Shaaban Abdelrahman |
| 20240833 | Yasmine Mohamed Maher |

### Who owns what (Phase 1)

| # | Part | Owner |
|---|---|---|
| 1 | Database (`schema.sql`, `sample_data.sql`, `clinic_user`) + Notification & Appointment Service (`/health` and the error format) | Youssef Ramadan |
| 2 | Doctor & Schedule Service (all endpoints, safe `reserve`) | Youssef Ayman |
| 3 | Patient Service (register, login, profile, visits) | Yasmine Mohamed |
| 4 | Billing Service (`GET /plans`) + service health and error-format work | Youssef Mohamed |
| 5 | JSP part 1: `login.jsp`, `register.jsp`, `LoginServlet`, `RegisterServlet`, session | Nada Shaaban |
| 6 | JSP part 2: `index.jsp`, `slots.jsp`, `DoctorServlet`, `SlotServlet`, Tomcat project and config | Marwan Khaled |

---

## 2. Architecture

| Part | Technology | Port | Owns tables | Calls |
|---|---|---|---|---|
| Web app (UI) | Java JSP + Jakarta Servlets on Tomcat 10.1 | 8080 | none | all services over REST/JSON |
| Appointment Service | Python / Flask | 5001 | `appointments` | Doctor, Patient, Billing, Notification |
| Doctor & Schedule Service | Python / Flask | 5002 | `doctors`, `slots` | none |
| Billing Service | Python / Flask | 5003 | `insurance_plans`, `invoices` | Doctor, Patient |
| Patient Service | Python / Flask | 5004 | `patients` | Billing |
| Notification Service | Python / Flask | 5005 | `notification_log` | Appointment, Patient, Doctor, Billing |
| Database | MySQL 8.0 / MariaDB 10.4.32 | 3306 | | |

Ground rules we follow in every service:

- A service runs SQL only on its own tables. Data from another service comes from its API.
- Every response is JSON, and every error uses one format:
  `{"error": {"code": "NOT_FOUND", "message": "..."}}`
- Calls between services use `requests` with `timeout=3`. If the other service is down, we return `503 SERVICE_UNAVAILABLE`.
- Parameterized SQL only, and passwords are stored hashed (`werkzeug.security`), never returned.
- Service URLs and database settings live in one `config.py` per service, and in `config.properties` for the web app.

---

## 3. Implemented Features

The project is developed in multiple phases. The following backend functionality has been implemented:

| Area | Implemented functionality |
|---|---|
| **Database** | `schema.sql` and `sample_data.sql`, including doctors, slots, patients, appointments, insurance plans, invoices, and notification logs. |
| **Doctor & Schedule Service (5002)** | Retrieve doctors and available slots, get slot details, reserve slots, and release slots. Slot reservation uses an atomic database update to prevent double booking. |
| **Patient Service (5004)** | Patient registration, login, profile retrieval, and completed-visit updates. Passwords are hashed. |
| **Billing Service (5003)** | Retrieve insurance plans, calculate billing quotes, create invoices, retrieve invoices, and cancel invoices. |
| **Appointment Service (5001)** | Book appointments, retrieve appointment details and lists, cancel appointments, complete appointments, and reschedule confirmed appointments. |
| **Notification Service (5005)** | Generate and log EMAIL and SMS notifications for confirmed, cancelled, completed, and rescheduled appointments. |
| **Web Application (8080)** | JSP pages and Jakarta Servlets for authentication, doctor browsing, and available-slot browsing. |

### Appointment Management

The Appointment Service supports the following operations:

- `POST /api/appointments/book` – Book a new appointment.
- `GET /api/appointments/{appointment_id}` – Retrieve an appointment.
- `GET /api/appointments` – Retrieve appointments using patient or doctor/date filters.
- `PUT /api/appointments/{appointment_id}/cancel` – Cancel an appointment.
- `PUT /api/appointments/{appointment_id}/complete` – Mark an appointment as completed.
- `PUT /api/appointments/{appointment_id}/reschedule` – Reschedule a confirmed appointment to another available slot belonging to the same doctor.

### Rescheduling Rules

- Only appointments with `CONFIRMED` status can be rescheduled.
- The new slot must exist, be available, and belong to the same doctor.
- The new slot is reserved before updating the appointment.
- The old slot is released after the appointment is successfully updated.
- A `RESCHEDULED` notification is sent after a successful reschedule.
- The existing appointment record is updated; a new appointment is not created.

### Notifications

The Notification Service supports these notification types:

- `CONFIRMED`
- `CANCELLED`
- `COMPLETED`
- `RESCHEDULED`

Notifications are generated as EMAIL and SMS messages and stored in `notification_log`. In the current implementation, messages are printed to the console rather than sent through an external email or SMS provider.

### Error Handling and Reliability

- Services use a consistent JSON error response format.
- Inter-service HTTP requests use timeouts.
- Slot reservation uses an atomic update to prevent two requests from booking the same slot.
- Compensation operations are used in booking and rescheduling workflows when certain steps fail.
- Operations across multiple microservices are not part of one distributed database transaction; some failure scenarios may require reconciliation.

### Testing Status

The Reschedule API has been tested using Postman for successful rescheduling and several validation and conflict scenarios, including unavailable slots, missing appointments, invalid slot IDs, and cancelled appointments.

Full end-to-end integration testing between the JSP web application and all backend microservices is still pending.

---

## 4. Requirements

| Software | Version | Used for |
|---|---|---|
| JDK | 17 or newer (we tested with JDK 26; JDK 21 LTS is recommended) | compiling and running the web app |
| Apache Tomcat | **10.1.x** (we used 10.1.62). Do not use 9 or 10.0 | runs the JSP/Servlet app |
| Apache NetBeans | 32 (it includes Maven) | opening, building and running the web app |
| Python | 3.8 or newer | the five Flask services |
| MySQL / MariaDB | MySQL 8.0 or MariaDB 10.4.32 | the `clinic_system` database |
| Git | any recent version | cloning the repository |
| Postman | any | testing the APIs |

**Python libraries** (from each service's `requirements.txt`): `Flask`, `mysql-connector-python`, `python-dotenv`, `requests`, `Werkzeug`.

**Java libraries** (downloaded by Maven from `webapp/pom.xml`): Gson 2.10.1, Jakarta Servlet API 6.0.0 (provided by Tomcat), JSTL 3.0.

---

## 5. Installation (Windows)

Install in this order.

### 5.1 Database Server

You can use either MySQL Server 8.0 or XAMPP (MariaDB).

**Option A: MySQL Server 8.0**

1. Install MySQL Server 8.0 using the MySQL Installer: <https://dev.mysql.com/downloads/installer>.
2. MySQL Workbench is optional and can be used to view and execute SQL queries.
3. Remember the `root` password you choose.
4. Make sure the MySQL service is running.

**Option B: XAMPP (MariaDB)**

1. Download and install XAMPP: <https://www.apachefriends.org/>.
2. Open the XAMPP Control Panel.
3. Start the MySQL module.
4. Open phpMyAdmin at <http://localhost/phpmyadmin/>.

### 5.2 Python

1. Open **CMD** and check that `winget` is available:

   ```cmd
   winget --version
   ```

2. Install Python 3.12 for the current user and add it to PATH:

   ```cmd
   winget install -e --id Python.Python.3.12 --override "/quiet InstallAllUsers=0 PrependPath=1 Include_pip=1"
   ```

3. Open a **new** CMD window and check:

   ```cmd
   python --version
   pip --version
   ```

### 5.3 JDK

1. Install **Temurin JDK 21** and enable both **Add to PATH** and **Set JAVA_HOME variable**:

   ```cmd
   winget install -e --id EclipseAdoptium.Temurin.21.JDK --custom "ADDLOCAL=FeatureMain,FeatureEnvironment,FeatureJarFileRunWith,FeatureJavaHome"
   ```

   Accept the Windows administrator prompt when it appears.

2. Open a **new** CMD window and check:

   ```cmd
   java -version
   javac -version
   echo %JAVA_HOME%
   ```

3. If `JAVA_HOME` is empty, find the JDK folder and set it from CMD:

   ```cmd
   dir "C:\Program Files\Eclipse Adoptium"
   setx JAVA_HOME "C:\Program Files\Eclipse Adoptium\<folder-name>"
   ```

   Replace `<folder-name>` with the folder shown by `dir` (for example `jdk-21.0.5.11-hotspot`). Do not add `\bin` at the end. Then open a new CMD window and run `echo %JAVA_HOME%` again.

### 5.4 Tomcat

1. Download **Apache Tomcat 10.1.x**, the **zip** from <https://tomcat.apache.org> (do not use the `.exe`).
2. Extract it to a short path without spaces, **outside Program Files**, for example `C:\apache-tomcat-10.1.62`.

### 5.5 NetBeans

1. Download **Apache NetBeans 32** from <https://netbeans.apache.org/download> and install it. Maven is already included.
2. Open **Tools → Servers → Add Server → Apache Tomcat or TomEE**. Set the server location to your Tomcat folder, enter any username and password (for example `admin` / `admin123`), keep **Create user if it does not exist** ticked, and click **Finish**.

---

## 6. Setup

### 6.1 Get the code

```cmd
git clone https://github.com/marwan5aled26/MediBook_Project.git
cd MediBook_Project
```

### 6.2 Create the database

**Option A: MySQL command line**

```cmd
mysql -u root -p < database\schema.sql
mysql -u root -p < database\sample_data.sql
```

You can also open the two files in MySQL Workbench and run them in the same order.

**Option B: XAMPP using phpMyAdmin**

1. Start the MySQL module from the XAMPP Control Panel.
2. Open <http://localhost/phpmyadmin/>.
3. Select **Import**.
4. Choose `database/schema.sql` and click **Import**.
5. Repeat the process with `database/sample_data.sql`.

`clinic_user` gets only `SELECT`, `INSERT` and `UPDATE` on `clinic_system`.

### 6.3 Python services

From the repository root, create one virtual environment and install the requirements of every service:

```cmd
python -m venv .venv
.venv\Scripts\activate
for %s in (appointment billing doctor notification patient) do pip install -r services\%s\requirements.txt
```

Create a `.env` file in the repository root:

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=clinic_system
DB_USER=clinic_user
DB_PASSWORD=1234
```

The services load their database settings from this root `.env` file using `python-dotenv`.

---

## 7. Running the system

### 7.1 Start the five services

Make sure MySQL or MariaDB is running. Open **five terminals** in the repository root. In each one activate the environment (`.venv\Scripts\activate`) and start one service:

| Terminal | Command | Port |
|---|---|---|
| 1 | `cd services\doctor` then `python app.py` | 5002 |
| 2 | `cd services\billing` then `python app.py` | 5003 |
| 3 | `cd services\patient` then `python app.py` | 5004 |
| 4 | `cd services\appointment` then `python app.py` | 5001 |
| 5 | `cd services\notification` then `python app.py` | 5005 |

Start **Billing before registering a patient with insurance**, because Patient checks the plan code through Billing.

Check that every service is up by opening these links. Each one must return `{"service": "...", "status": "UP"}`:

- <http://localhost:5001/health>
- <http://localhost:5002/health>
- <http://localhost:5003/health>
- <http://localhost:5004/health>
- <http://localhost:5005/health>

### 7.2 Start the web app (NetBeans)

1. **File → Open Project**, and choose the `webapp` folder (the one that contains `pom.xml`).
2. Right-click the project, **Properties → Run**, and set:
   - Server: **Apache Tomcat or TomEE**
   - Java EE Version: **Jakarta EE 10 Web**
   - Context Path: `/webapp`
   - Relative URL: `/login`
3. Right-click the project, **Run**. If NetBeans asks for a deployment server, choose Tomcat and tick **Remember Permanently**.
4. The browser opens <http://localhost:8080/webapp/login>.

---

## 8. Project structure

```text
MediBook_Project/
├── README.md
├── database/
│   ├── schema.sql
│   └── sample_data.sql
├── services/
│   ├── appointment/    app.py  config.py  database.py  requirements.txt
│   ├── doctor/         app.py  config.py  database.py  requirements.txt
│   ├── billing/        app.py  config.py  database.py  requirements.txt
│   ├── patient/        app.py  config.py  database.py  requirements.txt
│   └── notification/   app.py  config.py  database.py  requirements.txt
└── webapp/             Maven project (JSP + Servlets)
    ├── pom.xml
    └── src/main/
        ├── java/medibook/      servlets, ApiClient, AuthFilter, Config
        ├── resources/          config.properties (team number and service URLs)
        └── webapp/             JSP pages and css/
```

---

## 9. Project Status

- **Phase 1 – Foundations:** Completed.
- **Phase 2 – Core Services:** Backend implementation completed, including patient, doctor, billing, appointment, and notification functionality.
- **Phase 3 – Appointment Management:** Backend implementation completed, including cancellation, completion, and compensation workflows.
- **Optional Bonus:** Appointment rescheduling has been implemented and tested through Postman.
- **Remaining Work:** Full JSP–Backend integration testing and final end-to-end verification.
