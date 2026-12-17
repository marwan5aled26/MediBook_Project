<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:if test="${doctors == null}"><c:redirect url="/dashboard"/></c:if>
<c:set var="ctx" value="${pageContext.request.contextPath}"/>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${clinicName} - Doctor dashboard</title>
  <link rel="stylesheet" href="${ctx}/css/style.css">
</head>
<body>
  <div class="page">
    <div class="topbar">
      <span class="brand">${clinicName}</span>
    </div>

    <div class="card">
      <h2>Doctor dashboard</h2>

      <form class="filter" action="${ctx}/dashboard" method="get">
        <select name="doctor_id" aria-label="Doctor" required>
          <option value="">Choose a doctor</option>
          <c:forEach var="d" items="${doctors}">
            <option value="${d.doctorId}" ${d.doctorId == selectedDoctor ? 'selected' : ''}>
              <c:out value="${d.name}"/> (<c:out value="${d.specialty}"/>)
            </option>
          </c:forEach>
        </select>
        <input type="date" name="date" aria-label="Date" value="<c:out value='${selectedDate}'/>" required>
        <button type="submit">Show</button>
      </form>
    </div>

    <c:if test="${appointments != null}">
      <div class="card">
        <h2>Appointments on <c:out value="${selectedDate}"/></h2>

        <c:if test="${not empty success}">
          <div class="success"><c:out value="${success}"/></div>
        </c:if>

        <c:choose>
          <c:when test="${empty appointments}">
            <p class="muted">No appointments on this date. Try another date.</p>
          </c:when>
          <c:otherwise>
            <div class="table-wrap">
              <table>
                <tr>
                  <th>Time</th><th>No.</th><th>Patient</th><th>Reason</th><th>Status</th><th></th>
                </tr>
                <c:forEach var="a" items="${appointments}">
                  <tr>
                    <td><c:out value="${a.time}"/></td>
                    <td>#${a.id}</td>
                    <td><c:out value="${a.patientName}"/></td>
                    <td><c:out value="${a.reason}"/></td>
                    <td><span class="status ${a.status}"><c:out value="${a.status}"/></span></td>
                    <td>
                      <c:if test="${a.status == 'CONFIRMED'}">
                        <form action="${ctx}/dashboard" method="post">
                          <input type="hidden" name="appointment_id" value="${a.id}">
                          <input type="hidden" name="doctor_id" value="${selectedDoctor}">
                          <input type="hidden" name="date" value="<c:out value='${selectedDate}'/>">
                          <button type="submit" class="small">Mark completed</button>
                        </form>
                      </c:if>
                    </td>
                  </tr>
                </c:forEach>
              </table>
            </div>
          </c:otherwise>
        </c:choose>
      </div>
    </c:if>
  </div>
</body>
</html>
