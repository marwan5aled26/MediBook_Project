<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>Error</title>
  <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
  <div class="box">
    <h2>Something went wrong</h2>
    <div class="error"><c:out value="${message}"/></div>
    <div class="link"><a href="${pageContext.request.contextPath}/login">Back</a></div>
  </div>
</body>
</html>
