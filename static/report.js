(function () {
  const subIssues = JSON.parse(document.getElementById("sub-issues-data").textContent);
  const rules = JSON.parse(document.getElementById("priority-rules-data").textContent);
  const categorySelect = document.getElementById("category-select");
  const subIssueSelect = document.getElementById("subissue-select");
  const description = document.getElementById("description");
  const etaPreview = document.getElementById("eta-preview");

  function updateSubIssues() {
    const items = subIssues[categorySelect.value] || ["Other"];
    subIssueSelect.replaceChildren(...items.map((item) => new Option(item, item)));
    updateEta();
  }

  function updateEta() {
    const text = `${subIssueSelect.value} ${description.value}`.toLowerCase();
    const issue = subIssueSelect.value.toLowerCase();
    let tier = "Low";
    if (rules.critical.some((phrase) => text.includes(phrase))) tier = "Critical";
    else if (rules.high.some((phrase) => text.includes(phrase))) tier = "High";
    else if (rules.medium.includes(issue) || rules.medium.some((phrase) => text.includes(phrase))) tier = "Medium";
    if (rules.keywords.some((word) => text.includes(word))) {
      const tiers = ["Low", "Medium", "High", "Critical"];
      tier = tiers[Math.min(3, tiers.indexOf(tier) + 1)];
    }
    const labels = {Critical: "2–4 hours", High: "about 12 hours", Medium: "24–48 hours", Low: "3–5 days"};
    etaPreview.textContent = `Priority: ${tier} · Estimated completion: ${labels[tier]}`;
  }

  categorySelect.addEventListener("change", updateSubIssues);
  subIssueSelect.addEventListener("change", updateEta);
  description.addEventListener("input", updateEta);
  updateSubIssues();

  const photoInput = document.getElementById("photo-input");
  let photoProcessing = Promise.resolve();
  let isPreparingPhoto = false;
  photoInput.addEventListener("change", () => {
    const file = photoInput.files[0];
    if (!file || file.size <= 1_500_000 || !window.createImageBitmap) return;
    isPreparingPhoto = true;
    photoProcessing = (async () => {
      try {
        const bitmap = await createImageBitmap(file);
        const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
        const canvas = document.createElement("canvas");
        canvas.width = Math.round(bitmap.width * scale);
        canvas.height = Math.round(bitmap.height * scale);
        canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
        bitmap.close();
        const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.78));
        if (blob) {
          const transfer = new DataTransfer();
          transfer.items.add(new File([blob], file.name.replace(/\.[^.]+$/, ".jpg"), {type: "image/jpeg"}));
          photoInput.files = transfer.files;
        }
      } catch (error) {
        // Keep the original file when the browser cannot decode or resize it.
      } finally {
        isPreparingPhoto = false;
      }
    })();
  });
  document.getElementById("report-form").addEventListener("submit", async (event) => {
    if (!isPreparingPhoto) return;
    event.preventDefault();
    const form = event.currentTarget;
    await photoProcessing;
    form.requestSubmit();
  });

  document.querySelector('input[name="video"]').addEventListener("change", (event) => {
    const file = event.target.files[0];
    if (file && file.size > 4 * 1024 * 1024) {
      alert("Video must be 4 MB or smaller.");
      event.target.value = "";
    }
  });

  if (!window.L) return;
  const map = L.map("map").setView([20.5937, 78.9629], 5);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap contributors"
  }).addTo(map);
  let marker;

  function reverseGeocode(lat, lng) {
    fetch(`https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${lat}&lon=${lng}`)
      .then((response) => response.json())
      .then((data) => {
        if (data.display_name) document.getElementById("address").value = data.display_name;
      })
      .catch(() => {});
  }

  function setLocation(lat, lng) {
    document.getElementById("latitude").value = lat;
    document.getElementById("longitude").value = lng;
    if (marker) marker.setLatLng([lat, lng]);
    else {
      marker = L.marker([lat, lng], {draggable: true}).addTo(map);
      marker.on("dragend", () => {
        const point = marker.getLatLng();
        setLocation(point.lat, point.lng);
        reverseGeocode(point.lat, point.lng);
      });
    }
    map.setView([lat, lng], 16);
  }

  document.getElementById("locate-button").addEventListener("click", () => {
    if (!navigator.geolocation) {
      alert("Live location is not available in this browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition((position) => {
      const {latitude, longitude} = position.coords;
      setLocation(latitude, longitude);
      reverseGeocode(latitude, longitude);
    }, () => alert("Could not access your location."));
  });

  map.on("click", (event) => {
    setLocation(event.latlng.lat, event.latlng.lng);
    reverseGeocode(event.latlng.lat, event.latlng.lng);
  });
})();
