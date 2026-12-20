<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<%-- This page only shows data. DoctorServlet (/doctors) loads it; if someone opens
     index.jsp directly there is no data, so send them to the servlet. --%>
<c:if test="${doctors == null}"><c:redirect url="/doctors"/></c:if>
<fmt:setLocale value="en_US"/>
<c:set var="ctx" value="${pageContext.request.contextPath}"/>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>${clinicName} - Doctors</title>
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
      <h2>Our doctors</h2>

      <form class="filter" action="${ctx}/doctors" method="get">
        <select name="specialty">
          <option value="">All specialties</option>
          <c:forEach var="s" items="${specialties}">
            <option value="<c:out value='${s}'/>" ${s == selectedSpecialty ? 'selected' : ''}>
              <c:out value="${s}"/>
            </option>
          </c:forEach>
        </select>
        <button type="submit">Filter</button>
      </form>
    </div>

    <div class="card">
      <c:choose>
        <c:when test="${empty doctors}">
          <p class="muted">No doctors found.</p>
        </c:when>
        <c:otherwise>
          <table>
            <tr>
              <th>Doctor</th><th>Specialty</th><th>Room</th><th>Fee</th><th></th>
            </tr>
            <c:forEach var="d" items="${doctors}">
              <tr>
                <td><c:out value="${d.name}"/></td>
                <td><c:out value="${d.specialty}"/></td>
                <td><c:out value="${d.room}"/></td>
                <td><fmt:formatNumber value="${d.consultationFee}" minFractionDigits="2"
                                      maxFractionDigits="2" groupingUsed="false"/> EGP</td>
                <td><a class="btn" href="${ctx}/slots?doctor_id=${d.doctorId}">View slots</a></td>
              </tr>
            </c:forEach>
          </table>
        </c:otherwise>
      </c:choose>
    </div>
       <p class="link" style="text-align: right"><a href="${ctx}/my-appointments">View my appointments</a></p>
  </div>
</body>
</html>
