// Regression harness for the real GMLoaderNext AAsset implementation.
// Included after its functions by build_aasset_test.py; no game data required.
#include <atomic>
#include <thread>
#include <vector>

static unsigned char expected(int entry, size_t pos)
{
    return (pos * 37 + (pos >> 8) * 13 + entry * 71) & 255;
}

static void require(bool ok, const char *message)
{
    if (!ok) {
        fprintf(stderr, "FAIL: %s\n", message);
        exit(1);
    }
}

static bool read_check(void *asset, int entry, size_t pos, size_t size)
{
    unsigned char data[4096];
    if (AAsset_read_impl(asset, data, size) != (off_t)size)
        return false;
    for (size_t i = 0; i < size; ++i)
        if (data[i] != expected(entry, pos + i))
            return false;
    return true;
}

int main(int argc, char **argv)
{
    require(argc >= 2, "pass the generated fixture ZIP path");
    gmloader_config.apk_path = argv[1];
    auto mgr = AAssetManager_fromJava_impl(nullptr, nullptr);
    require(mgr != nullptr, "open manager");
    if (argc == 2) {
        auto a = AAssetManager_open_impl(mgr, "stream0", 2);
        require(a != nullptr, "open asset");
        require(AAsset_getLength_impl(a) == 65536, "length");
        require(read_check(a, 0, 0, 257), "first read");
        require(read_check(a, 0, 257, 257), "sequential reads preserve cursor");
        require(AAsset_seek_impl(a, -19, SEEK_CUR) == 495, "relative seek");
        require(read_check(a, 0, 495, 31), "read after relative seek");
        require(AAsset_seek_impl(a, -10, SEEK_END) == 65526, "end seek");
        require(read_check(a, 0, 65526, 10), "read tail");
        unsigned char byte;
        require(AAsset_read_impl(a, &byte, 1) == 0, "EOF");
        require(AAsset_read_impl(a, &byte, 1) == 0, "EOF stays at EOF");
        AAsset_close_impl(a);
        a = AAssetManager_open_impl(mgr, "stream0", 2);
        require(AAsset_seek_impl(a, 123, SEEK_SET) == 123, "seek before first read");
        require(read_check(a, 0, 123, 1024), "read after initial seek");
        AAsset_close_impl(a);
        puts("PASS: sequential reads, seek-before-read, SEEK_CUR/END, EOF");
    }

    // The portable-music patch should resolve the absolute path requested by
    // GameMaker to the relative saves/data/music entry in the .port archive.
    auto music = AAssetManager_open_impl(
        mgr, "/firmware-specific/ports/holygrail/saves/data/music/portable.ogg", 2);
    require(music != nullptr, "portable absolute music path resolves to relative ZIP entry");
    require(AAsset_getLength_impl(music) == 1024, "portable music asset length");
    unsigned char music_data[1024];
    require(AAsset_read_impl(music, music_data, sizeof(music_data)) == 1024,
            "portable music asset reads fully");
    for (size_t i = 0; i < sizeof(music_data); ++i)
        require(music_data[i] == ((i * 19 + 7) & 255), "portable music bytes match fixture");
    AAsset_close_impl(music);
    require(AAssetManager_open_impl(
        mgr, "/firmware-specific/ports/holygrail/saves/data/video/not-music.mp4", 2) == nullptr,
        "path fallback is limited to streamed music");
    puts("PASS: firmware-independent absolute music path resolves safely");

    // Simulate layered music plus rapid destroy/recreate on respawn, all
    // sharing the same archive manager as the runner's audio decoder threads.
    std::atomic<bool> start(false), failed(false);
    std::vector<std::thread> threads;
    for (int t = 0; t < 4; ++t) {
        threads.emplace_back([&, t] {
            while (!start.load()) std::this_thread::yield();
            for (int n = 0; n < 500 && !failed.load(); ++n) {
                char name[32];
                snprintf(name, sizeof(name), "stream%d", t);
                auto stream = AAssetManager_open_impl(mgr, name, 2);
                if (!stream) { failed = true; break; }
                size_t pos = (n * 997) % 50000;
                if (AAsset_getLength_impl(stream) != 65536 ||
                    AAsset_seek_impl(stream, pos, SEEK_SET) != (off_t)pos ||
                    !read_check(stream, t, pos, 4096) ||
                    !read_check(stream, t, pos + 4096, 4096))
                    failed = true;
                AAsset_close_impl(stream);
            }
        });
    }
    start = true;
    for (auto &thread : threads) thread.join();
    require(!failed, "concurrent open/seek/read/close corrupted asset bytes");
    puts("PASS: 2000 concurrent stream restarts, byte-exact reads");
    zip_discard(((AAssetManager_impl *)mgr)->apk);
    free(mgr);
}
