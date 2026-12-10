<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<%-- SlotServlet (/slots?doctor_id=1) loads this page; opened directly it has no data. --%>
<c:if test="${doctor == null}"><c:redirect url="/doctors"/></c:if>
<fmt:setLocale value="en_US"/>
<c:set var="ctx" value="${pageContext.request.contextPath}"/>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>${clinicName} - Slots</title>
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
      <a href="${ctx}/doctors">&larr; All doctors</a>
      <h2 style="margin-top:12px"><c:out value="${doctor.name}"/></h2>
      <div class="muted">
        <c:out value="${doctor.specialty}"/> &middot; Room <c:out value="${doctor.room}"/> &middot;
        <fmt:formatNumber value="${doctor.consultationFee}" minFractionDigits="2"
                          maxFractionDigits="2" groupingUsed="false"/> EGP
      </div>
    </div>

    <div class="card">
      <h2>Available slots</h2>
      <c:choose>
        <c:when test="${empty slotsByDate}">
          <p class="muted">No available slots for this doctor.</p>
        </c:when>
        <c:otherwise>
          <c:forEach var="entry" items="${slotsByDate}">
            <div class="date-title"><c:out value="${entry.key}"/></div>
            <div class="slots">
              <c:forEach var="slot" items="${entry.value}">
                <div class="slot">
                  <span class="time"><c:out value="${slot.startTime}"/></span>
                  <%-- the booking page (BookServlet / book.jsp) is built in Phase 2 --%>
                  <a class="btn" href="${ctx}/qoute?doctor_id=${doctor.doctorId}&amp;slot_id=${slot.slotId}">Book</a>
                </div>
              </c:forEach>
            </div>
          </c:forEach>
        </c:otherwise>
      </c:choose>
    </div>
  </div>
</body>
</html>
