<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>${clinicName} - Register</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
  <div class="box">
    <h2>${clinicName} - Register</h2>

    <c:if test="${not empty error}">
      <div class="error"><c:out value="${error}"/></div>
    </c:if>

    <form action="${pageContext.request.contextPath}/register" method="post">
      <label>Name</label>
      <input type="text" name="name" value="<c:out value='${param.name}'/>" required>

      <label>Email</label>
      <input type="email" name="email" value="<c:out value='${param.email}'/>" required>

      <label>Phone (11 digits, starts with 01)</label>
      <input type="text" name="phone" pattern="01[0-9]{9}" maxlength="11"
             value="<c:out value='${param.phone}'/>" required>

      <label>Password (at least 6 characters)</label>
      <input type="password" name="password" minlength="6" required>

      <label>Insurance plan</label>
      <select name="plan">
        <option value="">None</option>
        <option value="BASIC" ${param.plan == 'BASIC' ? 'selected' : ''}>BASIC</option>
        <option value="GOLD"  ${param.plan == 'GOLD'  ? 'selected' : ''}>GOLD</option>
        <option value="STAFF" ${param.plan == 'STAFF' ? 'selected' : ''}>STAFF</option>
      </select>

      <button type="submit">Register</button>
    </form>

    <div class="link">Already have an account?
      <a href="${pageContext.request.contextPath}/login">Login</a></div>
  </div>
</body>
</html>
