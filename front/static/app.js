// "시간 모름"을 선택하면 시간 입력을 막는다.
const timeUnknown = document.getElementById("time-unknown");
const birthTime = document.getElementById("birth-time");

if (timeUnknown && birthTime) {
  const sync = () => {
    birthTime.disabled = timeUnknown.checked;
  };
  timeUnknown.addEventListener("change", sync);
  // 뒤로 가기로 돌아오면 브라우저가 선택 상태를 되살리므로 다시 맞춘다.
  window.addEventListener("pageshow", sync);
}
