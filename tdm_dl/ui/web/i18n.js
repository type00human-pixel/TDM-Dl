"use strict";
// App-owned interface strings only. Provider names, releases and editorial text are protected.
window.TDM_I18N = (() => {
  const thai = {
    "App updates": "อัปเดตโปรแกรม",
    "Installed version": "เวอร์ชันที่ติดตั้ง",
    "Latest version": "เวอร์ชันล่าสุด",
    "Check for updates": "ตรวจสอบอัปเดต",
    "Download update": "ดาวน์โหลดอัปเดต",
    "A new version is available": "มีเวอร์ชันใหม่พร้อมดาวน์โหลด",
    "You're up to date": "คุณใช้เวอร์ชันล่าสุดแล้ว",
    "Check for a newer version of TDM Downloader.": "ตรวจสอบเวอร์ชันใหม่ของ TDM Downloader",
    "Download the update, close the app, then replace the installed application. Your settings are kept.": "ดาวน์โหลดอัปเดต ปิดโปรแกรม แล้วแทนที่แอปเดิม การตั้งค่าของคุณจะยังอยู่",

    "All qualities": "ทุกคุณภาพ",
    Unknown: "ไม่ระบุ",
    "Source quality": "คุณภาพต้นฉบับ",
    Home: "หน้าหลัก",
    Search: "ค้นหา",
    Explore: "สำรวจ",
    Collection: "คลังเพลง",
    Downloads: "ดาวน์โหลด",
    Settings: "ตั้งค่า",
    Preferences: "การตั้งค่า",
    "Support TDM Downloader": "สนับสนุน TDM Downloader",
    "Free and open source. Contributions are optional and help with maintenance and development.": "โปรแกรมฟรีและโอเพนซอร์ส การสนับสนุนเป็นไปตามสมัครใจ เพื่อช่วยดูแลและพัฒนาโปรแกรม",
    "Support on Ko-fi": "สนับสนุนผ่าน Ko-fi",
    "For you": "สำหรับคุณ",
    "Your collection": "คลังเพลงของคุณ",
    "Download queue": "คิวดาวน์โหลด",
    Ready: "พร้อมใช้งาน",
    Paused: "หยุดชั่วคราว",
    "Queue active": "กำลังดาวน์โหลด",
    "View all": "ดูทั้งหมด",
    "Show less": "แสดงน้อยลง",
    "Load more": "โหลดเพิ่มเติม",
    "Back to artist": "กลับไปหน้าศิลปิน",
    "View collection": "ดูคลังเพลง",
    "All genres & moods": "แนวเพลงและอารมณ์ทั้งหมด",
    "Top results": "ผลการค้นหารวม",
    Profiles: "ศิลปิน",
    Albums: "อัลบั้ม",
    Tracks: "เพลง",
    Playlists: "เพลย์ลิสต์",
    Videos: "วิดีโอ",
    Title: "ชื่อ",
    Type: "ประเภท",
    "Release date": "วันที่ออก",
    Quality: "คุณภาพ",
    Time: "เวลา",
    Album: "อัลบั้ม",
    Compilation: "ชุดรวมเพลง",
    "EP / Single": "EP / ซิงเกิล",
    "Album / source quality": "อัลบั้ม / คุณภาพต้นฉบับ",
    "Quality not provided": "ไม่มีข้อมูลคุณภาพ",
    "All releases": "ผลงานทั้งหมด",
    releases: "รายการ",
    "Artist display": "รูปแบบหน้าศิลปิน",
    "Grouped view": "แสดงแยกหมวด",
    "All releases table": "ตารางผลงานทั้งหมด",
    "Select all releases": "เลือกผลงานทั้งหมด",
    "Select all tracks": "เลือกเพลงทั้งหมด",
    "tracks": "เพลง",
    "Download selected": "ดาวน์โหลดที่เลือก",
    "Download artist": "ดาวน์โหลดผลงานศิลปิน",
    "Download album": "ดาวน์โหลดอัลบั้ม",
    "Download track": "ดาวน์โหลดเพลง",
    "Download video": "ดาวน์โหลดวิดีโอ",
    "Download playlist": "ดาวน์โหลดเพลย์ลิสต์",
    "Download mix": "ดาวน์โหลดมิกซ์",
    Refresh: "รีเฟรช",
    "Try again": "ลองอีกครั้ง",
    "Search music": "ค้นหาเพลง",
    "Results for": "ผลการค้นหาสำหรับ",
    "Find your music": "ค้นหาเพลงที่ต้องการ",
    "No matches found": "ไม่พบผลการค้นหา",
    "Try a different name or choose another result type.":
      "ลองใช้ชื่ออื่นหรือเปลี่ยนประเภทผลการค้นหา",
    "What would you like to hear?": "อยากฟังอะไรดี?",
    "Search by track, artist, album, or playlist.":
      "ค้นหาจากชื่อเพลง ศิลปิน อัลบั้ม หรือเพลย์ลิสต์",
    "Loading your music…": "กำลังโหลดรายการเพลง…",
    "Something needs attention": "เกิดปัญหาบางอย่าง",
    "Nothing here yet": "ยังไม่มีรายการ",
    "Try another category or refresh this page.": "ลองเลือกหมวดอื่นหรือรีเฟรชหน้านี้",
    "Log in": "เข้าสู่ระบบ",
    "Log out": "ออกจากระบบ",
    "Log in to TIDAL": "เข้าสู่ระบบ TIDAL",
    "Sign in to TIDAL": "เข้าสู่ระบบ TIDAL",
    "Not signed in": "ยังไม่ได้เข้าสู่ระบบ",
    "Signed in": "เข้าสู่ระบบแล้ว",
    "Connecting…": "กำลังเชื่อมต่อ…",
    "Connecting to TIDAL…": "กำลังเชื่อมต่อ TIDAL…",
    "Connecting to your saved TIDAL account…": "กำลังเชื่อมต่อบัญชี TIDAL ที่บันทึกไว้…",
    "Welcome to your music": "ยินดีต้อนรับสู่คลังเพลงของคุณ",
    "Sign in securely in your browser. This application never asks for your password.":
      "เข้าสู่ระบบอย่างปลอดภัยผ่านเบราว์เซอร์ โปรแกรมนี้จะไม่ขอรหัสผ่านของคุณ",
    "Signed in to TIDAL. Your saved session is restored when you open the app.":
      "เข้าสู่ระบบ TIDAL แล้ว โปรแกรมจะใช้เซสชันที่บันทึกไว้เมื่อเปิดครั้งต่อไป",
    "Open TIDAL": "เปิด TIDAL",
    "I've signed in · Check connection": "เข้าสู่ระบบแล้ว · ตรวจสอบการเชื่อมต่อ",
    "Checking connection…": "กำลังตรวจสอบการเชื่อมต่อ…",
    Cancel: "ยกเลิก",
    "Explore your music": "ดูเพลงของคุณ",
    "Manage account": "จัดการบัญชี",
    "TIDAL account": "บัญชี TIDAL",
    "1. Open TIDAL and approve this app in your browser.":
      "1. เปิด TIDAL และอนุญาตการเชื่อมต่อโปรแกรมในเบราว์เซอร์",
    "2. Return here and check the connection.":
      "2. กลับมาที่โปรแกรมแล้วกดตรวจสอบการเชื่อมต่อ",
    "YOUR TIDAL ACCOUNT": "บัญชี TIDAL ของคุณ",
    "CONNECT YOUR TIDAL ACCOUNT": "เชื่อมต่อบัญชี TIDAL",
    "MAKE IT YOURS": "ปรับให้เหมาะกับคุณ",
    "YOUR MUSIC": "เพลงของคุณ",
    "YOUR MUSIC, ON YOUR DEVICE": "เพลงของคุณบนอุปกรณ์นี้",
    "FIND YOUR NEXT FAVORITE": "ค้นพบเพลงโปรดใหม่",
    "MADE PERSONAL": "คลังเพลงของคุณ",
    "Discover music on TIDAL": "ค้นพบเพลงบน TIDAL",
    "Explore public playlists and new releases. Log in to download your favorites.":
      "ดูเพลย์ลิสต์สาธารณะและเพลงใหม่ เข้าสู่ระบบเพื่อดาวน์โหลดเพลงที่ชอบ",
    Discover: "ค้นพบ",
    "Your music starts here": "คลังเพลงของคุณเริ่มต้นที่นี่",
    "Your collection starts here": "เริ่มสะสมเพลงของคุณ",
    "Your queue is clear": "ไม่มีรายการในคิว",
    "Choose music and add it to your downloads.":
      "เลือกเพลงแล้วเพิ่มลงในคิวดาวน์โหลด",
    "Saved albums and playlists,": "อัลบั้มและเพลย์ลิสต์ที่บันทึกไว้",
    "ready to take with you.": "พร้อมให้คุณพกไปฟัง",
    "Saved albums": "อัลบั้มที่บันทึกไว้",
    "Your playlists": "เพลย์ลิสต์ของคุณ",
    "Choose an album": "เลือกอัลบั้ม",
    "Search or open an album from your collection.": "ค้นหาหรือเปิดอัลบั้มจากคลังเพลง",
    "Search for an artist, album, or playlist to start downloading.":
      "ค้นหาศิลปิน อัลบั้ม หรือเพลย์ลิสต์เพื่อเริ่มดาวน์โหลด",
    "Download progress and queue controls.": "ติดตามความคืบหน้าและจัดการคิวดาวน์โหลด",
    "Clear completed": "ล้างรายการที่เสร็จแล้ว",
    "Pause queue": "หยุดคิวชั่วคราว",
    "Resume queue": "ทำคิวต่อ",
    Completed: "เสร็จแล้ว",
    Failed: "ล้มเหลว",
    Skipped: "ข้ามแล้ว",
    Downloading: "กำลังดาวน์โหลด",
    Queued: "รอในคิว",
    Change: "เปลี่ยน",
    "Save changes": "บันทึกการเปลี่ยนแปลง",
    "Settings saved.": "บันทึกการตั้งค่าแล้ว",
    "Includes all options from the original Preferences.":
      "รวมตัวเลือกทั้งหมดจากหน้าตั้งค่าเดิม",
    "All download options from the original Preferences, organized in one place.":
      "รวมการตั้งค่าดาวน์โหลดทั้งหมดไว้ในหน้าเดียว",
    Interface: "หน้าตาโปรแกรม",
    "Choose how the application is displayed.": "เลือกภาษาที่ใช้แสดงในโปรแกรม",
    "Application language": "ภาษาโปรแกรม",
    Audio: "เสียง",
    "Source quality is separate from the format saved on your device.":
      "คุณภาพเสียงต้นฉบับแยกจากรูปแบบไฟล์ที่บันทึกในเครื่อง",
    "Source audio quality": "คุณภาพเสียงต้นฉบับ",
    "Save audio as": "บันทึกเสียงเป็น",
    "Original audio": "รูปแบบต้นฉบับ",
    Lossless: "ไม่สูญเสียคุณภาพ (Lossless)",
    "Hi-Res Lossless": "ความละเอียดสูงแบบ Lossless",
    "Download Dolby Atmos": "ดาวน์โหลดเสียง Dolby Atmos",
    "Atmos tracks keep their original format.": "เพลง Atmos จะเก็บรูปแบบต้นฉบับไว้",
    "ALAC preserves the downloaded audio; it does not improve a lossy source.":
      "ALAC รักษาคุณภาพเสียงที่ดาวน์โหลดมา แต่ไม่ได้เพิ่มคุณภาพให้ต้นฉบับที่บีบอัดแบบสูญเสียข้อมูล",
    "Extract FLAC from MP4": "แยกเสียง FLAC ออกจาก MP4",
    "Download videos": "อนุญาตให้ดาวน์โหลดวิดีโอ",
    "Convert videos to MP4": "แปลงวิดีโอเป็น MP4",
    "Artwork & lyrics": "ภาพปกและเนื้อเพลง",
    "Keep your collection organized with artwork and metadata.":
      "จัดเก็บภาพปก เนื้อเพลง และข้อมูลกำกับไฟล์ให้เป็นระเบียบ",
    "Cover size": "ขนาดภาพปก",
    "Original size": "ขนาดต้นฉบับ",
    "Embed cover artwork": "ฝังภาพปกในไฟล์",
    "Save album cover separately": "บันทึกภาพปกแยกเป็นไฟล์",
    "Embed lyrics": "ฝังเนื้อเพลงในไฟล์",
    "Save lyrics as a separate file": "บันทึกเนื้อเพลงเป็นไฟล์แยก",
    "Mark explicit tracks in metadata": "ทำเครื่องหมายเนื้อหา Explicit ในข้อมูลเพลง",
    "Downloads & storage": "การดาวน์โหลดและที่เก็บไฟล์",
    "Choose where and how downloads are saved.": "เลือกตำแหน่งและวิธีบันทึกไฟล์",
    "Download folder": "โฟลเดอร์ดาวน์โหลด",
    "Skip existing files": "ข้ามไฟล์ที่มีอยู่แล้ว",
    "Use symbolic links": "ใช้ลิงก์สัญลักษณ์ (Symlink)",
    "Create playlists": "สร้างไฟล์เพลย์ลิสต์",
    "Randomize download delay": "สุ่มเวลาหน่วงระหว่างการดาวน์โหลด",
    "Concurrent downloads": "จำนวนดาวน์โหลดพร้อมกัน",
    "Video quality": "คุณภาพวิดีโอ",
    "FFmpeg executable": "ไฟล์โปรแกรม FFmpeg",
    "Required for Apple Lossless conversion.":
      "จำเป็นสำหรับการแปลงเป็น Apple Lossless",
    "File organization": "การจัดโฟลเดอร์และชื่อไฟล์",
    "Use the same naming templates as the existing application.":
      "กำหนดรูปแบบโฟลเดอร์และชื่อไฟล์ด้วยตัวแปรเดิมของโปรแกรม",
    "Use primary album artist for folders": "ใช้ศิลปินหลักของอัลบั้มตั้งชื่อโฟลเดอร์",
    "Minimum track-number digits": "จำนวนหลักขั้นต่ำของเลขลำดับเพลง",
    "Track path template": "รูปแบบชื่อและโฟลเดอร์เพลง",
    "Video path template": "รูปแบบชื่อและโฟลเดอร์วิดีโอ",
    "Album path template": "รูปแบบชื่อและโฟลเดอร์อัลบั้ม",
    "Playlist path template": "รูปแบบชื่อและโฟลเดอร์เพลย์ลิสต์",
    "Mix path template": "รูปแบบชื่อและโฟลเดอร์มิกซ์",
    "Search tracks, videos, albums, artists, playlists":
      "ค้นหาเพลง วิดีโอ อัลบั้ม ศิลปิน หรือวางลิงก์ TIDAL",
    "Go back": "ย้อนกลับ",
    "Go forward": "ไปข้างหน้า",
    "Open download queue": "เปิดคิวดาวน์โหลด",
    "Close queue": "ปิดคิวดาวน์โหลด",
    "Open TIDAL account": "เปิดหน้าบัญชี TIDAL",
    "Pause or resume queue": "หยุดคิวชั่วคราวหรือทำต่อ",
    "Explicit content": "เนื้อหา Explicit",
    "Source quality and saved format follow your settings.":
      "คุณภาพต้นฉบับและรูปแบบไฟล์เป็นไปตามการตั้งค่า",
    "Sign in to TIDAL to browse and download music.":
      "เข้าสู่ระบบ TIDAL เพื่อดูรายการและดาวน์โหลดเพลง",
    "This request timed out. Please try again.":
      "คำขอใช้เวลานานเกินไป กรุณาลองอีกครั้ง",
    "Select at least one track.": "เลือกรายการอย่างน้อยหนึ่งรายการ",
    "These items are unavailable for download.": "รายการเหล่านี้ไม่พร้อมให้ดาวน์โหลด",
    "Unsupported interface language.": "ยังไม่รองรับภาษาที่เลือก",
    "Paste a single TIDAL share link or embed HTML.":
      "วางลิงก์แชร์หรือ HTML ฝังสื่อของ TIDAL เพียงหนึ่งรายการ",
    "Wait for the current TIDAL request to finish before signing out.":
      "รอให้คำขอ TIDAL ปัจจุบันเสร็จก่อนออกจากระบบ",
    "Finish or remove queued downloads before signing out.":
      "ดาวน์โหลดให้เสร็จหรือลบรายการในคิวก่อนออกจากระบบ",
    "Please wait for downloads to finish before changing settings.":
      "รอให้ดาวน์โหลดเสร็จก่อนเปลี่ยนการตั้งค่า",
    "Video downloads are turned off.": "ปิดการดาวน์โหลดวิดีโออยู่",
    "Enable video downloads in Preferences.": "เปิดการดาวน์โหลดวิดีโอในการตั้งค่า",
    "Showing the first 100 items. Download the whole album or playlist to include all items.":
      "แสดง 100 รายการแรก หากต้องการทุกรายการให้ดาวน์โหลดทั้งอัลบั้มหรือเพลย์ลิสต์",
    "Choose the application language. TIDAL titles and editorial content stay unchanged.":
      "เลือกภาษาของโปรแกรม โดยชื่อและเนื้อหาจาก TIDAL จะไม่เปลี่ยนภาษา",
    "Original keeps the downloaded format. Apple Lossless (ALAC .m4a) preserves the source audio resolution for Apple Music. Requires FFmpeg; does not improve lossy sources. Dolby Atmos is kept in its original format.":
      "ต้นฉบับ: เก็บรูปแบบที่ดาวน์โหลดมา / Apple Lossless (ALAC .m4a): รักษาความละเอียดเสียงเพื่อใช้งานกับ Apple Music ต้องมี FFmpeg และไม่เพิ่มคุณภาพจากต้นฉบับแบบสูญเสียข้อมูล ส่วน Dolby Atmos จะคงรูปแบบเดิม",
    "Skip download if file already exists.": "ข้ามการดาวน์โหลดเมื่อมีไฟล์นั้นอยู่แล้ว",
    "Embed lyrics in audio file, if lyrics are available.":
      "ฝังเนื้อเพลงไว้ในไฟล์เสียง หากมีเนื้อเพลงให้บริการ",
    "Use only the primary album artist for folder paths instead of track artists.":
      "ใช้เฉพาะศิลปินหลักของอัลบั้มในการตั้งชื่อโฟลเดอร์ แทนรายชื่อศิลปินของแต่ละเพลง",
    "Save lyrics to separate *.lrc file, if lyrics are available.":
      "บันทึกเนื้อเพลงแยกเป็นไฟล์ .lrc หากมีเนื้อเพลงให้บริการ",
    "Allow download of videos.": "อนุญาตให้ดาวน์โหลดวิดีโอ",
    "Activate randomized download delay to mimic human behaviour.":
      "สุ่มหน่วงเวลาระหว่างการดาวน์โหลดแต่ละรายการ",
    "Where to store the downloaded media.": "โฟลเดอร์หลักสำหรับเก็บไฟล์ที่ดาวน์โหลด",
    'Desired audio download quality: "LOW" (96kbps), "HIGH" (320kbps), "LOSSLESS" (16 Bit, 44,1 kHz), "HI_RES_LOSSLESS" (up to 24 Bit, 192 kHz)':
      "คุณภาพเสียงที่ต้องการ: LOW 96 kbps, HIGH 320 kbps, LOSSLESS 16-bit/44.1 kHz, HI_RES_LOSSLESS สูงสุด 24-bit/192 kHz โดยขึ้นอยู่กับต้นฉบับ",
    'Desired video download quality: "360", "480", "720", "1080"':
      "ความละเอียดวิดีโอที่ต้องการ: 360p, 480p, 720p หรือ 1080p",
    "Download Dolby Atmos audio streams if available.":
      "ขอสตรีมเสียง Dolby Atmos หากเพลงนั้นรองรับ",
    "Where to download albums and how to name the items.":
      "กำหนดโฟลเดอร์และรูปแบบชื่อไฟล์เมื่อดาวน์โหลดอัลบั้ม",
    "Where to download playlists and how to name the items.":
      "กำหนดโฟลเดอร์และรูปแบบชื่อไฟล์เมื่อดาวน์โหลดเพลย์ลิสต์",
    "Where to download mixes and how to name the items.":
      "กำหนดโฟลเดอร์และรูปแบบชื่อไฟล์เมื่อดาวน์โหลดมิกซ์",
    "Where to download tracks and how to name the items.":
      "กำหนดโฟลเดอร์และรูปแบบชื่อไฟล์เมื่อดาวน์โหลดเพลง",
    "Where to download videos and how to name the items.":
      "กำหนดโฟลเดอร์และรูปแบบชื่อไฟล์เมื่อดาวน์โหลดวิดีโอ",
    "Videos are downloaded as MPEG Transport Stream (TS) files. With this option each video will be converted to MP4. FFmpeg must be installed.":
      "วิดีโอต้นฉบับดาวน์โหลดเป็น MPEG Transport Stream (.ts) เปิดตัวเลือกนี้เพื่อแปลงเป็น MP4 โดยต้องมี FFmpeg",
    "Path to FFmpeg binary file (executable). Only necessary if FFmpeg is not set in $PATH. Mandatory for Windows: The directory of `ffmpeg.exe` must be set in %PATH%.":
      "ตำแหน่งไฟล์โปรแกรม FFmpeg ระบุเมื่อระบบหา FFmpeg จาก PATH ไม่พบ",
    "The square dimensions of the cover image embedded into the track. Possible values: 80, 160, 320, 640, 1280, origin.":
      "ขนาดภาพปกแบบสี่เหลี่ยมที่ฝังในไฟล์ เลือกได้ 80, 160, 320, 640, 1280 พิกเซล หรือขนาดต้นฉบับ",
    "Embed album cover into file.": "ฝังภาพปกอัลบั้มไว้ในไฟล์เสียง",
    "Mark explicit tracks with '🅴' in track title (only applies to metadata).":
      "เพิ่มเครื่องหมาย 🅴 ในชื่อเพลงภายในข้อมูลกำกับไฟล์ มีผลเฉพาะเมทาดาทา",
    "Save cover to 'cover.jpg', if an album is downloaded.":
      "บันทึกปกเป็นไฟล์ cover.jpg เมื่อดาวน์โหลดอัลบั้ม",
    "Extract FLAC audio tracks from MP4 containers and save them as `*.flac` (uses FFmpeg).":
      "แยกเสียง FLAC ออกจากไฟล์ MP4 แล้วบันทึกเป็น .flac โดยใช้ FFmpeg",
    "Minimum length of the album track count, will be padded with zeroes (0). To disable padding set this to 1.":
      "จำนวนหลักขั้นต่ำของเลขลำดับเพลง โดยเติมเลข 0 ด้านหน้า ตั้งเป็น 1 เพื่อไม่เติมเลข",
    "Maximum concurrent number of downloads (threads).":
      "จำนวนรายการดาวน์โหลดสูงสุดที่ทำงานพร้อมกัน",
    "If enabled the tracks of albums, playlists and mixes will be downloaded to the track directory but symlinked accordingly.":
      "เก็บไฟล์จริงในโฟลเดอร์เพลง แล้วสร้าง Symlink ไปยังตำแหน่งอัลบั้ม เพลย์ลิสต์ และมิกซ์ เพื่อลดไฟล์ซ้ำ",
    "Creates a '_playlist.m3u8' file for downloaded albums, playlists and mixes.":
      "สร้างไฟล์ _playlist.m3u8 เมื่อดาวน์โหลดอัลบั้ม เพลย์ลิสต์ หรือมิกซ์",
  };
  Object.assign(thai, {
    "Mark explicit tracks": "ทำเครื่องหมายเนื้อหา Explicit",
    "Choose where and how your music is saved.": "เลือกตำแหน่งและวิธีบันทึกเพลง",
    "Link tracks instead of duplicating files": "ใช้ลิงก์แทนการเก็บไฟล์เพลงซ้ำ",
    "Use symbolic links for tracks shared across playlists and albums.":
      "สร้าง Symlink สำหรับเพลงเดียวกันที่อยู่ในหลายอัลบั้มหรือเพลย์ลิสต์",
    "Create playlist files": "สร้างไฟล์เพลย์ลิสต์",
    "Delay between downloads": "หน่วงเวลาระหว่างการดาวน์โหลด",
    ARTIST: "ศิลปิน",
    TRACK: "เพลง",
    ALBUM: "อัลบั้ม",
    VIDEO: "วิดีโอ",
  });
  Object.assign(thai, {
    "Sign-in cancelled. You can start again whenever you are ready.":
      "ยกเลิกการเข้าสู่ระบบแล้ว เริ่มใหม่ได้เมื่อต้องการ",
    "This sign-in link has expired. Start sign-in again.":
      "ลิงก์เข้าสู่ระบบหมดอายุแล้ว กรุณาเริ่มใหม่",
    "TIDAL returned an invalid sign-in link. Please try again.":
      "TIDAL ส่งลิงก์เข้าสู่ระบบที่ไม่ถูกต้อง กรุณาลองอีกครั้ง",
    "Sign in to connect your TIDAL account.":
      "เข้าสู่ระบบเพื่อเชื่อมต่อบัญชี TIDAL ของคุณ",
    "Could not restore your session. Please sign in again.":
      "เชื่อมต่อเซสชันเดิมไม่ได้ กรุณาเข้าสู่ระบบอีกครั้ง",
    "Could not start sign-in. Check your connection and try again.":
      "เริ่มเข้าสู่ระบบไม่ได้ ตรวจสอบอินเทอร์เน็ตแล้วลองอีกครั้ง",
    "Sign-in is not complete yet. Please try again.":
      "ยังเข้าสู่ระบบไม่สำเร็จ กรุณาลองตรวจสอบอีกครั้ง",
    "Could not finish sign-in. Please try again.":
      "เข้าสู่ระบบไม่สำเร็จ กรุณาลองอีกครั้ง",
    "Showing the first 10,000 releases per category.":
      "แสดงสูงสุด 10,000 ผลงานต่อหมวด",
    "Public recommendations will appear here when TIDAL is available.":
      "รายการแนะนำสาธารณะจะแสดงเมื่อเชื่อมต่อ TIDAL ได้",
    "Discover your next favorite": "ค้นพบเพลงโปรดใหม่",
  });
  Object.assign(thai, {
    "Search or paste a TIDAL link": "ค้นหาหรือวางลิงก์ TIDAL",
    "Saved as": "บันทึกเป็น",
    "Original video (.ts)": "วิดีโอต้นฉบับ (.ts)",
    "Music video": "มิวสิกวิดีโอ",
    "Link expires at": "ลิงก์หมดอายุเวลา",
    "Your password is entered only on TIDAL.":
      "กรอกรหัสผ่านเฉพาะบนเว็บ TIDAL เท่านั้น",
    source: "ต้นฉบับ",
  });
  const protectedText =
    "[data-tidal], .card, .genre-card, .hero h1, .artist-bio, .track-title, .release-title, .tracks tbody td.muted, .avatar";
  function text(value, language) {
    if (language !== "th") return value;
    if (thai[value]) return thai[value];
    const count = value.match(/^(?:·\s*)?(\d+) items?$/);
    if (count) return count[1] + " รายการ";
    const added = value.match(/^(\d+) item\(s\) added to downloads\.$/);
    if (added) return "เพิ่ม " + added[1] + " รายการลงในคิวแล้ว";
    for (const [prefix, translated] of [
      ["Download ", "ดาวน์โหลด "],
      ["Remove ", "นำออก "],
      ["Select ", "เลือก "],
      ["Choose ", "เลือก "],
    ]) {
      if (value.startsWith(prefix))
        return (
          translated +
          (thai[value.slice(prefix.length)] || value.slice(prefix.length))
        );
    }
    return value;
  }
  function apply(root, language) {
    document.documentElement.lang = language;
    if (!root || language !== "th") return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      if (!node.parentElement || node.parentElement.closest(protectedText))
        continue;
      const trimmed = node.nodeValue.trim();
      if (trimmed)
        node.nodeValue = node.nodeValue.replace(
          trimmed,
          text(trimmed, language),
        );
    }
    for (const element of root.querySelectorAll(
      "[placeholder], [aria-label], [title]",
    )) {
      for (const attr of ["placeholder", "aria-label", "title"]) {
        if (
          (!element.closest(protectedText) || attr === "aria-label") &&
          element.hasAttribute(attr)
        )
          element.setAttribute(
            attr,
            text(element.getAttribute(attr), language),
          );
      }
    }
  }
  return { text, apply, thai };
})();
