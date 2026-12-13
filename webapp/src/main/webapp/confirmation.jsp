<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%-- BookServlet (/confirmation) loads this page; opened directly it has no data. --%>
<c:if test="${booking == null}"><c:redirect url="/doctors"/></c:if>
<c:set var="ctx" value="${pageContext.request.contextPath}"/>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>${clinicName} - Appointment confirmed</title>
  <link rel="stylesheet" href="${ctx}/css/style.css">
</head>
<body>
  <div class="page">
    <div class="topbar">
      <span class="brand">${clinicName}</span>
      <span>Hello, <c:out value="${sessionScope.patient_name}"/> |
        <a href="${ctx}/logout">Logout</a></span>
    </div>

    <div class="card">
      <h2>Appointment confirmed</h2>
      <div class="success">Your appointment is booked.</div>

      <table>
        <tr><td>Appointment number</td><td>#<c:out value="${booking.appointmentId}"/></td></tr>
        <tr><td>Status</td><td><c:out value="${booking.status}"/></td></tr>
        <tr><td>Doctor</td><td><c:out value="${booking.doctorName}"/></td></tr>
        <tr><td>Room</td><td><c:out value="${booking.room}"/></td></tr>
        <tr><td>Date</td><td><c:out value="${booking.slotDate}"/></td></tr>
        <tr><td>Time</td><td><c:out value="${booking.startTime}"/></td></tr>
        <tr><td><b>Total to pay</b></td><td><b><c:out value="${booking.total}"/></b></td></tr>
      </table>

      <c:choose>
        <c:when test="${booking.notificationSent}">
          <div class="success" style="margin-top:16px">
            A confirmation was sent to you by email and SMS.
          </div>
        </c:when>
        <c:otherwise>
          <div class="warning" style="margin-top:16px">
            Your appointment is confirmed, but we could not send the confirmation message.
          </div>
        </c:otherwise>
      </c:choose>

      <p class="link">
        <a href="${ctx}/doctors">&larr; Back to doctors</a>
        <%-- add a link to "My appointments" here when MyAppointmentsServlet exists (Phase 3) --%>
      </p>
    </div>
  </div>
</body>
</html>
