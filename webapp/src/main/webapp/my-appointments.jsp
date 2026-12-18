<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%-- View only: the listing servlet supplies appointments and, when enabled, a session token. --%>
<c:set var="ctx" value="${pageContext.request.contextPath}"/>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>My Appointments | <c:out value="${requestScope.clinicName}"/></title>
  <link rel="stylesheet" href="${ctx}/css/style.css">
  <style>
    td button { width: auto; margin-top: 0; }
    td button:disabled { background: #e3e8ee; color: #384655; cursor: not-allowed; }
  </style>
</head>
<body>
  <div class="page">
    <header class="topbar">
      <span class="brand"><c:out value="${requestScope.clinicName}"/></span>
      <span>Hello, <c:out value="${sessionScope.patient_name}"/> |
        <a href="${ctx}/logout">Logout</a></span>
    </header>

    <main class="card">
      <h2>My Appointments</h2>
      <c:choose>
        <c:when test="${requestScope.appointments == null}">
          <p>Appointments have not been loaded.</p>
        </c:when>
        <c:when test="${empty requestScope.appointments}">
          <p>You have no appointments yet.</p>
        </c:when>
        <c:otherwise>
          <table>
            <thead>
              <tr>
                <th scope="col">Appointment ID</th>
                <th scope="col">Status</th>
                <th scope="col">Action</th>
              </tr>
            </thead>
            <tbody>
              <c:forEach var="appointment" items="${requestScope.appointments}">
                <tr>
                  <td>#<c:out value="${appointment.appointment_id}"/></td>
                  <td><c:out value="${appointment.status}"/></td>
                  <td>
                    <c:choose>
                      <c:when test="${appointment.status != 'CONFIRMED'}">None</c:when>
                      <c:otherwise>
                        <a class="btn" href="${ctx}/reschedule?appointment_id=<c:out value='${appointment.appointment_id}'/>">Reschedule</a>
                        <c:choose>
                          <c:when test="${requestScope.cancelEnabled and not empty requestScope.cancelToken}">
                            <form method="post" action="${ctx}/cancel-appointment" style="display:inline">
                              <input type="hidden" name="appointment_id" value="<c:out value='${appointment.appointment_id}'/>">
                              <input type="hidden" name="cancel_token" value="<c:out value='${requestScope.cancelToken}'/>">
                              <button type="submit">Cancel</button>
                            </form>
                          </c:when>
                          <c:otherwise>
                            <button type="button" disabled>Cancel (not connected)</button>
                          </c:otherwise>
                        </c:choose>
                      </c:otherwise>
                    </c:choose>
                  </td>
                </tr>
              </c:forEach>
            </tbody>
          </table>
        </c:otherwise>
      </c:choose>
      <p class="link"><a href="${ctx}/doctors">&larr; Back to doctors</a></p>
    </main>
  </div>
</body>
</html>
