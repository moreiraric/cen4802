FROM eclipse-temurin:21-jre
WORKDIR /app
ARG APP_VERSION=2
ENV APP_VERSION=${APP_VERSION}
COPY target/cen4802-1.0-SNAPSHOT.jar app.jar
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "app.jar"]
