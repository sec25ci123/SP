
package com.sentrapulse

import android.app.Activity
import android.os.Bundle
import android.content.Intent
import android.net.Uri
import android.widget.*
import android.view.Gravity
import android.graphics.Color
import android.os.Handler
import android.os.Looper
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.io.DataOutputStream
import java.util.concurrent.Executors

class MainActivity : Activity() {

    private val PICK_VIDEOS = 100
    private val selectedVideos = mutableListOf<Uri>()

    private val serverUrl = "https://sp-yuwv.onrender.com/analyze"

    private val executor = Executors.newSingleThreadExecutor()
    private val handler = Handler(Looper.getMainLooper())

    private lateinit var statusText: TextView
    private lateinit var videoText: TextView
    private lateinit var analyseButton: Button

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val layout = LinearLayout(this)
        layout.orientation = LinearLayout.VERTICAL
        layout.setPadding(24, 32, 24, 24)
        layout.setBackgroundColor(Color.rgb(15, 23, 42))

        val title = TextView(this)
        title.text = "🚨 SentraPulse"
        title.textSize = 28f
        title.setTextColor(Color.WHITE)
        title.gravity = Gravity.CENTER
        layout.addView(title)

        val subtitle = TextView(this)
        subtitle.text = "Smart Crowd Safety Monitoring"
        subtitle.textSize = 15f
        subtitle.setTextColor(Color.LTGRAY)
        subtitle.gravity = Gravity.CENTER
        layout.addView(subtitle)

        val upload = Button(this)
        upload.text = "UPLOAD CAMERA VIDEOS"
        layout.addView(upload)

        videoText = TextView(this)
        videoText.text = "No videos selected"
        videoText.setTextColor(Color.WHITE)
        layout.addView(videoText)

        analyseButton = Button(this)
        analyseButton.text = "START AI ANALYSIS"
        layout.addView(analyseButton)

        statusText = TextView(this)
        statusText.text = "🟢 System ready"
        statusText.textSize = 18f
        statusText.setTextColor(Color.GREEN)
        layout.addView(statusText)

        upload.setOnClickListener {
            val intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            intent.type = "video/*"
            intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
            intent.addCategory(Intent.CATEGORY_OPENABLE)
            startActivityForResult(intent, PICK_VIDEOS)
        }

        analyseButton.setOnClickListener {
            if (selectedVideos.isEmpty()) {
                statusText.text = "Please upload videos first"
            } else {
                startAnalysis()
            }
        }

        setContentView(layout)
    }

    private fun startAnalysis() {

        analyseButton.isEnabled = false

        executor.execute {

            val results = mutableListOf<String>()

            try {
                for ((index, uri) in selectedVideos.withIndex()) {

                    handler.post {
                        statusText.text =
                            "Uploading and analysing video ${index + 1}/${selectedVideos.size}..."
                        statusText.setTextColor(Color.YELLOW)
                    }

                    val result = uploadVideo(uri, index + 1)
                    results.add(result)
                }

                handler.post {
                    statusText.text = results.joinToString("\n\n")
                    statusText.setTextColor(Color.WHITE)
                    analyseButton.isEnabled = true
                }

            } catch (e: Exception) {

                handler.post {
                    statusText.text =
                        "AI analysis failed:\n${e.message ?: "Unknown error"}"
                    statusText.setTextColor(Color.RED)
                    analyseButton.isEnabled = true
                }
            }
        }
    }

    private fun uploadVideo(uri: Uri, videoNumber: Int): String {

        val boundary = "SentraPulseBoundary${System.currentTimeMillis()}"

        val connection =
            URL(serverUrl).openConnection() as HttpURLConnection

        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = 120000
            connection.readTimeout = 600000
            connection.doOutput = true
            connection.doInput = true

            connection.setRequestProperty(
                "Content-Type",
                "multipart/form-data; boundary=$boundary"
            )

            connection.setChunkedStreamingMode(1024 * 1024)

            val mimeType =
                contentResolver.getType(uri) ?: "video/mp4"

            DataOutputStream(connection.outputStream).use { output ->

                output.writeBytes("--$boundary\r\n")
                output.writeBytes(
                    "Content-Disposition: form-data; name=\"video\"; filename=\"video$videoNumber.mp4\"\r\n"
                )
                output.writeBytes(
                    "Content-Type: $mimeType\r\n\r\n"
                )

                contentResolver.openInputStream(uri)?.use { input ->

                    val buffer = ByteArray(8192)

                    while (true) {
                        val bytesRead = input.read(buffer)
                        if (bytesRead == -1) break

                        output.write(buffer, 0, bytesRead)
                    }

                } ?: throw Exception("Cannot read selected video")

                output.writeBytes("\r\n")
                output.writeBytes("--$boundary--\r\n")
                output.flush()
            }

            val responseCode = connection.responseCode

            val responseStream =
                if (responseCode in 200..299) {
                    connection.inputStream
                } else {
                    connection.errorStream
                }

            val response = responseStream?.bufferedReader()?.use {
                it.readText()
            } ?: ""

            if (responseCode !in 200..299) {
                throw Exception("Server error $responseCode: $response")
            }

            val json = JSONObject(response)

            val people =
                json.optInt("peak_people_detected", 0)

            val risk =
                json.optString("risk_level", "UNKNOWN")

            val frames =
                json.optInt("total_frames", 0)

            return """
                VIDEO $videoNumber
                People detected (peak): $people
                Risk level: $risk
                Frames analysed: $frames
            """.trimIndent()

        } finally {
            connection.disconnect()
        }
    }

    @Deprecated("Legacy activity result API")
    override fun onActivityResult(
        requestCode: Int,
        resultCode: Int,
        data: Intent?
    ) {
        super.onActivityResult(requestCode, resultCode, data)

        if (requestCode == PICK_VIDEOS && resultCode == RESULT_OK) {

            selectedVideos.clear()

            data?.clipData?.let { clip ->

                for (i in 0 until minOf(clip.itemCount, 6)) {
                    selectedVideos.add(clip.getItemAt(i).uri)
                }

            } ?: data?.data?.let {
                selectedVideos.add(it)
            }

            videoText.text =
                "${selectedVideos.size} video(s) selected"
        }
    }

    override fun onDestroy() {
        executor.shutdown()
        super.onDestroy()
    }
}
