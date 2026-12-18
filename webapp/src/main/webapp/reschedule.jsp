<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%-- F2: pick a new slot for one CONFIRMED appointment. RescheduleServlet (/reschedule) loads the slots. --%>
<c:if test="${requestScope.slots == null}"><c:redirect url="/my-appointments"/></c:if>
<c:set var="ctx" value="${pageContext.request.contextPath}"/>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Reschedule | <c:out value="${requestScope.clinicName}"/></title>
  <link rel="stylesheet" href="${ctx}/css/style.css">
</head>
<body>
  <div class="page">
    <header class="topbar">
      <span class="brand"><c:out value="${requestScope.clinicName}"/></span>
      <span>Hello, <c:out value="${sessionScope.patient_name}"/> |
        <a href="${ctx}/logout">Logout</a></span>
    </header>

    <main class="card">
      <h2>Reschedule appointment #<c:out value="${requestScope.appointmentId}"/></h2>

      <c:choose>
        <c:when test="${empty requestScope.slots}">
          <p>This doctor has no free slots right now. Try again later.</p>
        </c:when>
        <c:otherwise>
          <form method="post" action="${ctx}/reschedule">
            <input type="hidden" name="appointment_id"
                   value="<c:out value='${requestScope.appointmentId}'/>">
            <table>
              <thead>
                <tr>
                  <th scope="col">Pick</th>
                  <th scope="col">Date</th>
                  <th scope="col">Time</th>
                </tr>
              </thead>
              <tbody>
                <c:forEach var="slot" items="${requestScope.slots}">
                  <tr>
                    <td><input type="radio" name="new_slot_id" required
                               value="<c:out value='${slot.slot_id}'/>"></td>
                    <td><c:out value="${slot.date}"/></td>
                    <td><c:out value="${slot.time}"/></td>
                  </tr>
                </c:forEach>
              </tbody>
            </table>
            <button type="submit">Confirm new slot</button>
          </form>
        </c:otherwise>
      </c:choose>

      <p class="link"><a href="${ctx}/my-appointments">&larr; Back to my appointments</a></p>
    </main>
  </div>
</body>
</html>
