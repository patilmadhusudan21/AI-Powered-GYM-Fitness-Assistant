function sendMessage() {
    let input = document.getElementById("userInput");
    let chatBox = document.getElementById("chatBox");

    let message = input.value.trim();
    if (message === "") return;

    chatBox.innerHTML += `
        <div class="user-msg">
            <div class="user-bubble">${message}</div>
        </div>
    `;

    fetch("/ask_ai", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({message: message})
    })
    .then(res => res.json())
    .then(data => {
        chatBox.innerHTML += `
            <div class="ai-msg">
                <div class="ai-bubble">${data.reply}</div>
            </div>
        `;
        chatBox.scrollTop = chatBox.scrollHeight;
    });

    input.value = "";
}
