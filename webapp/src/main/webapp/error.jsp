<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="ctx" value="${pageContext.request.contextPath}"/>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Error</title>
  <link rel="stylesheet" href="${ctx}/css/style.css">
</head>
<body>
  <div class="box">
    <h2>Something went wrong</h2>
    <div class="error">
      <c:out value="${empty message ? 'The page could not be loaded, please try again' : message}"/>
    </div>
    <div class="link">
      <a href="${ctx}/dashboard">Back to Doctor Dashboard</a> |
      <a href="${ctx}/doctors">Browse Doctors</a>
    </div>
  </div>
</body>
</html>
