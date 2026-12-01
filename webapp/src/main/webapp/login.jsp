<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>${clinicName} - Login</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
  <div class="box">
    <h2>${clinicName} - Login</h2>

    <c:if test="${param.registered == '1'}">
      <div class="success">Account created. Please log in.</div>
    </c:if>
    <c:if test="${not empty error}">
      <div class="error"><c:out value="${error}"/></div>
    </c:if>

    <form action="${pageContext.request.contextPath}/login" method="post">
      <label>Email</label>
      <input type="email" name="email" value="<c:out value='${param.email}'/>" required>

      <label>Password</label>
      <input type="password" name="password" required>

      <button type="submit">Login</button>
    </form>

    <div class="link">New patient?
      <a href="${pageContext.request.contextPath}/register">Create an account</a></div>
  </div>
</body>
</html>
