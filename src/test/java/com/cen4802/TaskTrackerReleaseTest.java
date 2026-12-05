package com.cen4802;

import org.junit.jupiter.api.Test;
import org.springframework.boot.WebApplicationType;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.ui.ExtendedModelMap;
import org.thymeleaf.context.Context;
import org.thymeleaf.spring6.SpringTemplateEngine;

import static org.junit.jupiter.api.Assertions.assertTrue;

class TaskTrackerReleaseTest {
    @Test
    void homepageDisplaysTheConfiguredReleaseVersion() {
        try (ConfigurableApplicationContext application = new SpringApplicationBuilder(Main.class)
                .web(WebApplicationType.NONE)
                .properties("app.version=3")
                .run()) {
            ExtendedModelMap model = new ExtendedModelMap();
            String view = application.getBean(TaskController.class).showTasks(model);
            Context templateContext = new Context();
            templateContext.setVariables(model);
            String html = application.getBean(SpringTemplateEngine.class).process(view, templateContext);
            assertTrue(html.contains("Task Tracker — Version 3"));
        }
    }
}
