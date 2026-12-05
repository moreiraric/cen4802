package com.cen4802;

import org.springframework.stereotype.Controller;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;

import java.util.ArrayList;
import java.util.List;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Controller
public class TaskController {

    private static final Logger logger =
            LoggerFactory.getLogger(TaskController.class);

    private final List<Task> tasks = new ArrayList<>();

    @Value("${app.version:2}")
    private String appVersion = "2";

    public TaskController() {
        tasks.add(new Task("Finish Java assignment"));
        tasks.add(new Task("Study Git and GitHub"));
        tasks.add(new Task("Submit project"));
    }

    @GetMapping("/")
    public String showTasks(Model model) {
        logger.info("Displaying task list: taskCount={}", tasks.size());

        model.addAttribute("tasks", tasks);
        model.addAttribute("taskCount", tasks.size());
        model.addAttribute("appVersion", appVersion);

        logger.debug("Returning index view");
        return "index";
    }

    @PostMapping("/add")
    public String addTask(@RequestParam String description) {
        if (description != null && !description.trim().isEmpty()) {
            String trimmedDescription = description.trim();
            tasks.add(new Task(trimmedDescription));

            logger.info("Task added: descriptionLength={}, taskCount={}",
                    trimmedDescription.length(), tasks.size());
        } else {
            logger.warn("Task creation rejected: description is blank");
        }

        return "redirect:/";
    }

    @PostMapping("/done")
    public String completeTask(@RequestParam int index) {
        if (index >= 0 && index < tasks.size()) {
            tasks.remove(index);

            logger.info("Task completed: index={}, remainingTaskCount={}",
                    index, tasks.size());
        } else {
            logger.warn("Task completion rejected: invalidIndex={}, taskCount={}",
                    index, tasks.size());
        }

        return "redirect:/";
    }

    @PostMapping("/clear")
    public String clearTasks() {
        int removedCount = tasks.size();
        tasks.clear();

        logger.info("Task list cleared: removedCount={}, remainingTaskCount={}",
                removedCount, tasks.size());

        return "redirect:/";
    }
}
