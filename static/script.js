const themeButton = document.querySelector("#theme-toggle");

themeButton.addEventListener("click", function() {

    document.body.classList.toggle("dark-theme");

    if (document.body.classList.contains("dark-theme")) {
        themeButton.textContent = "Светлая тема";
    } else {
        themeButton.textContent = "Тёмная тема";
    }

});


const attendButton = document.querySelector("#attend-button");

if (attendButton) {

    attendButton.addEventListener("click", async function() {

        attendButton.disabled = true;

        const eventId = attendButton.dataset.eventId;
        const action = attendButton.dataset.action;

        const message = document.querySelector("#attendance-message");

        let url = `/events/${eventId}/attend`;

        if (action === "cancel") {
            url = `/events/${eventId}/cancel-attendance`;
        }

        try {

            const response = await fetch(url, {
                method: "POST"
            });

            if (response.status === 401) {
                window.location.href = "/login";
                return;
            }

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail);
            }

            document.querySelector("#attendees-count").textContent = data.count;

            const participantsList = document.querySelector("#participants-list");

            participantsList.innerHTML = "";

            for (const username of data.attendees) {

                const item = document.createElement("li");
                item.textContent = username;

                participantsList.appendChild(item);
            }

            participantsList.hidden = data.count === 0;

            document.querySelector("#participants-empty").hidden = data.count > 0;

            message.className = "success";
            if (action === "attend") {

                attendButton.textContent = "Не пойду";
                attendButton.dataset.action = "cancel";

                message.textContent = "Вы записались на мероприятие!";

            } else {

                attendButton.textContent = "Я пойду";
                attendButton.dataset.action = "attend";

                message.textContent = "Вы отменили запись.";

            }

        } catch (error) {
            message.className = "auth-error";

            message.textContent = error.message || "Произошла ошибка.";

        } finally {

            attendButton.disabled = false;

        }

    });

}
