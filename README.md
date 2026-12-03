# MediBook-7: Clinic Appointment System

**Course:** IS434 Service-Oriented Architecture, team programming project
**Team number (T):** 7
**Status:** Phase 1 (Foundations) submitted. Later phases are listed at the end.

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
| 4 | Billing Service (`GET /plans`) +  Service (`/health` and the error format) | Youssef Mohamed |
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
| Database | MySQL 8.0, database `clinic_system` | 3306 | | |

Ground rules we follow in every service:
- A service runs SQL only on its own tables. Data from another service comes from its API.
- Every response is JSON, and every error uses one format:
  `{"error": {"code": "NOT_FOUND", "message": "..."}}`
- Calls between services use `requests` with `timeout=3`. If the other service is down, we return `503 SERVICE_UNAVAILABLE`.
- Parameterized SQL only, and passwords are stored hashed (`werkzeug.security`), never returned.
- Service URLs and database settings live in one `config.py` per service, and in `config.properties` for the web app.

---

## 3. What we built in Phase 1

| Area | What works |
|---|---|
| **Database** | `schema.sql` (all 7 tables) and `sample_data.sql` (5 doctors, 20 slots, 3 insurance plans), plus a limited `clinic_user` |
| **Doctor & Schedule (5002)** | `GET /api/doctors` (optional `?specialty=`), `GET /api/doctors/{id}`, `GET /api/doctors/{id}/slots` (optional `?date=`, available slots only), `GET /api/slots/{id}`, `PUT /api/slots/{id}/reserve`, `PUT /api/slots/{id}/release`. Reserving is one atomic `UPDATE ... WHERE status='AVAILABLE'` followed by a `rowcount` check, so two patients cannot book the same slot |
| **Patient (5004)** | `POST /api/patients/register` (validation, hashed password, checks the insurance plan by calling Billing), `POST /api/patients/login`, `GET /api/patients/{id}`, `PUT /api/patients/{id}/visits` |
| **Billing (5003)** | `GET /api/billing/plans/{plan_code}` |
| **Appointment (5001) and Notification (5005)** | `GET /health` and the common JSON error format |
| **Web app (8080)** | `register.jsp`, `login.jsp` (with logout and a session), `index.jsp` (doctors with a specialty filter), `slots.jsp` (free slots grouped by date), `error.jsp`. A filter sends any visitor without a session to the login page |

Not part of Phase 1 yet: booking, notification sending, cancel/complete, the doctor dashboard and the Postman collection. Some Billing quote/invoice code already exists in `services/billing/app.py` as an early draft for Phase 2.

---

## 4. Requirements

| Software | Version | Used for |
|---|---|---|
| JDK | 17 or newer (we tested with JDK 26; JDK 21 LTS is recommended) | compiling and running the web app |
| Apache Tomcat | **10.1.x** (we used 10.1.62). Do not use 9 or 10.0 | runs the JSP/Servlet app |
| Apache NetBeans | 32 (it includes Maven) | opening, building and running the web app |
| Python | 3.8 or newer | the five Flask services |
| MySQL | 8.0 | the `clinic_system` database |
| Git | any recent version | cloning the repository |
| Postman  | any | testing the APIs |

**Python libraries** (from each service's `requirements.txt`): `Flask`, `mysql-connector-python`, `python-dotenv`, `requests`, `Werkzeug`.

**Java libraries** (downloaded by Maven from `webapp/pom.xml`): Gson 2.10.1, Jakarta Servlet API 6.0.0 (provided by Tomcat), JSTL 3.0.

---

## 5. Installation (Windows)

Install in this order.

### 5.1 MySQL
1. Install **MySQL Server 8.0** with the MySQL Installer from <https://dev.mysql.com/downloads/installer>.
2. Select **MySQL Workbench** in installation window is a important choice to viewing and editing queries.
3. Remember the `root` password you choose.
4. Make sure the MySQL service is running.

### 5.2 Python
1. Open **CMD** and check that `winget` is available:
   ```
   winget --version
   ```
2. Install Python 3.12 for the current user and add it to PATH:
   ```
   winget install -e --id Python.Python.3.12 --override "/quiet InstallAllUsers=0 PrependPath=1 Include_pip=1"
   ```
3. Open a **new** CMD window and check:
   ```
   python --version
   pip --version
   ```

### 5.3 JDK
1. Install **Temurin JDK 21** and enable both **Add to PATH** and **Set JAVA_HOME variable**:
   ```
   winget install -e --id EclipseAdoptium.Temurin.21.JDK --custom "ADDLOCAL=FeatureMain,FeatureEnvironment,FeatureJarFileRunWith,FeatureJavaHome"
   ```
   Accept the Windows administrator prompt when it appears.
2. Open a **new** CMD window and check:
   ```
   java -version
   javac -version
   echo %JAVA_HOME%
   ```
3. If `JAVA_HOME` is empty, find the JDK folder and set it from CMD:
   ```
   dir "C:\Program Files\Eclipse Adoptium"
   setx JAVA_HOME "C:\Program Files\Eclipse Adoptium\<folder-name>"
   ```
   Replace `<folder-name>` with the folder shown by `dir` (for example `jdk-21.0.5.11-hotspot`). Do not add `\bin` at the end. Then open a new CMD window and run `echo %JAVA_HOME%` again.

### 5.4 Tomcat
1. Download **Apache Tomcat 10.1.x**, the **zip** from <https://tomcat.apache.org> (do not use the `.exe`).
2. Extract it to a short path without spaces, **outside `Program Files`**, for example `C:\apache-tomcat-10.1.62`.

### 5.5 NetBeans
1. Download **Apache NetBeans 32** from <https://netbeans.apache.org/download> and install it. Maven is already included.
2. Open **Tools, Servers, Add Server, Apache Tomcat or TomEE**. Set the server location to your Tomcat folder, enter any username and password (for example `admin` / `admin123`), keep **Create user if it does not exist** ticked, and click **Finish**.

---

## 6. Setup

### 6.1 Get the code
```
git clone https://github.com/marwan5aled26/MediBook_Project.git
cd MediBook_Project
```

### 6.2 Create the database
```
mysql -u root -p < database\schema.sql
mysql -u root -p < database\sample_data.sql
```
You can also open the two files in MySQL Workbench and run them in the same order.

`clinic_user` gets only `SELECT`, `INSERT` and `UPDATE` on `clinic_system`.

### 6.3 Python services
From the repository root, create one virtual environment and install the requirements of every service:
```
python -m venv venv
venv\Scripts\activate
for %s in (appointment billing doctor notification patient) do pip install -r services\%s\requirements.txt
```

Each service reads its database settings from its own `.env` file.
```
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=clinic_system
DB_USER=clinic_user
DB_PASSWORD=1234
```

---

## 7. Running the system

### 7.1 Start the five services
Make sure MySQL is running. Open **five terminals** in the repository root. In each one activate the environment (`venv\Scripts\activate`) and start one service:

| Terminal | Command | Port |
|---|---|---|
| 1 | `cd services\doctor` then `python app.py` | 5002 |
| 2 | `cd services\billing` then `python app.py` | 5003 |
| 3 | `cd services\patient` then `python app.py` | 5004 |
| 4 | `cd services\appointment` then `python app.py` | 5001 |
| 5 | `cd services\notification` then `python app.py` | 5005 |

Start **Billing before registering a patient with insurance**, because Patient checks the plan code through Billing.

Check that every service is up by opening these links. Each one must return `{"service": "...", "status": "UP"}`:
- <http://localhost:5001/health>, <http://localhost:5002/health>, <http://localhost:5003/health>, <http://localhost:5004/health>, <http://localhost:5005/health>

### 7.2 Start the web app (NetBeans)
1. **File, Open Project**, and choose the `webapp` folder (the one that contains `pom.xml`).
2. Right-click the project, **Properties, Run**, and set:
   - Server: **Apache Tomcat or TomEE**
   - Java EE Version: **Jakarta EE 10 Web**
   - Context Path: `/webapp`
   - Relative URL: `/login`
3. Right-click the project, **Run**. If NetBeans asks for a deployment server, choose Tomcat and tick **Remember Permanently**.
4. The browser opens <http://localhost:8080/webapp/login>.

---

## 8. Project structure

```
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

## 9. Next phases

- **Phase 2:** Billing quote and invoices, Appointment book and read endpoints, Notification Service, `book.jsp` and `confirmation.jsp`, and the Postman collection.
- **Phase 3:** cancel and complete flows, compensation and clean 503 handling, `myappointments.jsp`, the doctor dashboard, and optionally the reschedule bonus.