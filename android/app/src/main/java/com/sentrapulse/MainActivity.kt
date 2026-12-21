
package com.sentrapulse

import android.app.Activity
import android.os.Bundle
import android.content.Intent
import android.net.Uri
import android.widget.*
import android.view.Gravity
import android.graphics.Color

class MainActivity : Activity() {

    private val PICK_VIDEOS = 100
    private val selectedVideos = mutableListOf<Uri>()

    private lateinit var statusText: TextView
    private lateinit var videoText: TextView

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

        val analyse = Button(this)
        analyse.text = "START AI ANALYSIS"
        layout.addView(analyse)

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

        analyse.setOnClickListener {
            if (selectedVideos.isEmpty()) {
                statusText.text = "Please upload videos first"
            } else {
                statusText.text =
                    "Videos selected: ${selectedVideos.size}\nAI engine integration pending"
            }
        }

        setContentView(layout)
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
}
