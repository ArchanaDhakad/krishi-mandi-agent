document.getElementById("whatsappShareBtn").addEventListener("click", () => {
    if (!latestReportText) return;
    const baseWa = "https://wa.me";
    window.open(baseWa + encodeURIComponent(latestReportText), "_blank");
});

submitBtn.addEventListener("click", async () => {
    const textVal = textQueryInput.value.trim();
    const imgFile = cropImageInput.files[0];

    if (!textVal && !recordedAudioBlob && !imgFile) {
        alert("कृपया फसल और मात्रा लिखें, आवाज़ संदेश रिकॉर्ड करें, या फसल की फोटो लगाएं!");
        return;
    }

    const formData = new FormData();
    formData.append("farmer_name", document.getElementById("farmerName").value || "किसान भाई");
    formData.append("text_query", textVal);
    formData.append("lang_mode", document.getElementById("langMode").value);
    formData.append("voice_speed", document.getElementById("voiceSpeed").value);

    if (recordedAudioBlob) {
        formData.append("audio", recordedAudioBlob, "voice_note.webm");
    }
    if (imgFile) {
        formData.append("image", imgFile);
    }

    document.getElementById("loader").style.display = "block";
    document.getElementById("resultSection").style.display = "none";

    try {
        const response = await fetch("/api/analyze", { method: "POST", body: formData });
        const data = await response.json();

        if (!response.ok) throw new Error(data.detail || "सर्वर त्रुटि");

        document.getElementById("hindiReplyText").innerText = data.hindi_reply;
        document.getElementById("aiReplyAudio").src = data.audio_url;

        const bestMandi = data.spoilage_analysis[0] || {};
        document.getElementById("sourceTransparencyBox").innerHTML = `
            <strong>📡 डेटा सत्यापन (Data Verification):</strong><br>
            • मंडी भाव स्रोत: ${bestMandi.data_source || "प्रमाणित मंडी औसत दर"}<br>
            • मौसम एवं वाहन: ${bestMandi.weather_source || "औसत तापमान"} | आवश्यक वाहन: <strong>${bestMandi.vehicle_info || "1 वाहन"}</strong>
        `;

        const ext = data.extracted_data;
        document.getElementById("extractedBox").innerHTML = `
            <div><strong>🌾 फसल:</strong> ${ext.crop}</div>
            <div><strong>⚖️ कुल मात्रा:</strong> ${Number(ext.quantity_kg).toLocaleString('en-IN')} किग्रा</div>
            <div><strong>📍 स्थान:</strong> ${ext.location}</div>
            <div><strong>⭐ गुणवत्ता श्रेणी:</strong> ${ext.quality_grade}</div>
        `;

        document.getElementById("poolBox").innerText = `ℹ️ ${data.pooling_result.message}`;

        const maxProfit = Math.max(...data.spoilage_analysis.map(m => m.net_profit_solo), 1);
        document.getElementById("mandiTable").innerHTML = data.spoilage_analysis.map((m, idx) => {
            const pct = Math.max(10, Math.round((m.net_profit_solo / maxProfit) * 100));
            return `
                <div class="mandi-item ${idx === 0 ? 'best' : ''}">
                    <strong>${idx === 0 ? '🏆 सर्वश्रेष्ठ विकल्प: ' : ''}${m.mandi}</strong> — ₹${m.price_per_kg}/किग्रा (${m.distance_km} किमी)
                    <div class="bar-bg"><div class="bar-fill" style="width:${pct}%"></div></div>
                    <small>वाहन (${m.vehicle_info}): ₹${Number(m.solo_transport_cost).toLocaleString('en-IN')} | मौसम नुकसान जोखिम: ${m.spoilage_pct}% (-₹${Number(m.spoilage_loss).toLocaleString('en-IN')})</small><br>
                    <strong>शुद्ध मुनाफा (Net Profit): ₹${Number(m.net_profit_solo).toLocaleString('en-IN')}</strong>
                </div>
            `;
        }).join("");

        latestReportText = `🌾 *कृषिमित्र AI मंडी रिपोर्ट*\n${data.hindi_reply}`;
        document.getElementById("resultSection").style.display = "block";
        loadHistory();
    } catch (err) {
        alert("त्रुटि: " + err.message);
    } finally {
        document.getElementById("loader").style.display = "none";
    }
});