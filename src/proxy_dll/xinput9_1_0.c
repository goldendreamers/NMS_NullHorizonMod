/*
 * Null Horizon — Minimal Proton-Safe XINPUT9_1_0 Proxy DLL + GetText Hook
 * Build with Zig 0.14+:
 *   zig cc -target x86_64-windows-gnu -O2 -shared -s \
 *       xinput9_1_0.c xinput9_1_0.def -o xinput9_1_0.dll -lws2_32
 */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winsock2.h>
#include <ws2tcpip.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Verified RVAs & prologues for Steam NMS buildid 26924890 */
#define RVA_GETTEXT       0x2c493b0ULL
#define RVA_GETTEXT_CSTR  0x2c49580ULL

#define ID_HASH_CAP       16384U   /* power of 2; >= 2.5x ~5,215 puzzle IDs */
#define CACHE_SLOTS       512U
#define MAX_TEXT_BYTES    512U
#define AI_SERVER_PORT    17420

typedef const char* (*GetText_fn)(void* lang_mgr, const char* fixed_id);
typedef const char* (*GetTextCStr_fn)(void* lang_mgr, const char* id, const char* fallback);

typedef DWORD (WINAPI *PFN_XInputGetState)(DWORD, void*);
typedef DWORD (WINAPI *PFN_XInputSetState)(DWORD, void*);
typedef DWORD (WINAPI *PFN_XInputGetCapabilities)(DWORD, DWORD, void*);

static HMODULE g_real_xinput = NULL;
static PFN_XInputGetState g_orig_get_state = NULL;
static PFN_XInputSetState g_orig_set_state = NULL;
static PFN_XInputGetCapabilities g_orig_get_caps = NULL;

static GetText_fn g_orig_gettext = NULL;
static GetTextCStr_fn g_orig_gettext_cstr = NULL;

static CRITICAL_SECTION g_lock;
static volatile LONG g_initialized = 0;
static volatile LONG g_wsa_ready = 0;
static FILE* g_log = NULL;

/* FNV-1a 64-bit open-addressed table of dialogue IDs loaded from dialogue_ids.txt */
static uint64_t g_id_hashes[ID_HASH_CAP];
static int g_id_count = 0;

/* Ring/LRU cache of rewritten dialogue text */
typedef struct {
    uint64_t key_hash;
    uint32_t seq;
    char text[MAX_TEXT_BYTES];
} CacheSlot;

static CacheSlot g_cache[CACHE_SLOTS];
static uint32_t g_cache_seq = 1;
static volatile LONG g_current_act = 1;
static volatile LONG g_branch_mode = 0; /* 0=undecided, 1=escape, 2=fight */
static char g_bin_path[MAX_PATH] = {0};
static ULONGLONG g_attach_tick = 0;
static __thread int g_in_hook = 0;

typedef struct {
    const char* id;
    const char* text;
} NHLocEntry;

static const NHLocEntry g_nh_loc[] = {
    {"NH_ACT1_TITLE_1", "Null Horizon: The Ultimatum"},
    {"NH_ACT1_SUB_1", "Subjugator Triangulation Inbound"},
    {"NH_ACT1_DESC_1", "Encrypted Null Horizon telemetry locks onto your analog suit. Launch into space in your Starship to answer your Holo-Communicator and choose whether to Escape & Keep Running or Stay & Fight."},
    {"NH_ACT1_OBJ", "ACT I // Answer Null Horizon Hail"},
    {"NH_ACT1_MSG_COMMS", "Launch into Space in your Starship to answer the Null Horizon Ultimatum [X]"},
    {"NH_ACT1_OSD_COMMS", "INCOMING NULL HORIZON INTERCEPT"},
    {"NH_ULT_TITLE", "NULL HORIZON // TRANSMISSION INTERCEPT"},
    {"NH_ULT_TEXT", "Static tears open across your cockpit console. Subjugator hunter-killers are triangulation-locking your sector. Two survival protocols remain—make your call:"},
    {"NH_ULT_OPT_ESCAPE", "Keep Running — Cut transponder power and escape the system"},
    {"NH_ULT_OPT_FIGHT", "Stay & Fight — Jam the lattice and engage incoming Subjugators"},
    {"NH_ULT_RES_ESCAPE", "Signal masked. Ghost Run coordinates uploaded—warp to a neighboring star system and disappear into the frontier."},
    {"NH_ULT_RES_FIGHT", "Lattice jammed! Subjugator raiders are dropping on your signature—destroy the squadron and seize an Ancient Monolith."},
    {"NH_ESC_TITLE_1", "Null Horizon: Ghost Run"},
    {"NH_ESC_SUB_1", "Running Dark Across the Frontier"},
    {"NH_ESC_DESC_1", "You chose to run. Hunters still come, one at a time, with a long null interval between them. Mask your wake, dock, then leave with Iris, Keel, and Vess for a new star system. The crew calls that system a quiet star."},
    {"NH_ESC_OBJ", "GHOST RUN // Escape Subjugator Dragnet"},
    {"NH_ESC_MSG_WARP", "Open the Galaxy Map in space and warp to a neighboring star system"},
    {"NH_ESC_MSG_SHELTER", "Locate and reach a planetary Shelter to scrub residual tracking static"},
    {"NH_ESC_MSG_STATION", "Dock inside the system Space Station to go completely dark"},
    {"NH_FGT_TITLE_1", "Null Horizon: Stand & Fight"},
    {"NH_FGT_SUB_1", "Breaking the Subjugator Lattice"},
    {"NH_FGT_DESC_1", "You chose to stay and fight. Destroy the first hunter squadron, break a monolith cipher, and plant a haven. The lattice then strikes back in heavier waves. Destroy every ship in a wave before the next one comes."},
    {"NH_FGT_OBJ", "STAND & FIGHT // Clear Raiders & Hold Sector"},
    {"NH_FGT_MSG_COMBAT", "Destroy the pursuing Subjugator raiders in space combat"},
    {"NH_FGT_MSG_MONO", "Locate and commune with an Ancient Monolith to break the lattice cipher"},
    {"NH_FGT_MSG_BASE", "Construct a Base Computer or habitat part to anchor a Haven relay"},
    {"NH_SURVEY_OSD", "SUBJUGATOR SIGNAL DETECTED"},
    {"NH_SURVEY_HUD", "Null Horizon Signal Sweep"},
    {"NH_SW_TITLE_1", "Null Horizon: Change Protocol"},
    {"NH_SW_SUB_1", "The choice stays open"},
    {"NH_SW_DESC_1", "Open this whenever you want to stop running and fight, or stop fighting and run. The quest you pick replaces the one you are on, and the quest you leave is cleared from the log."},
    {"NH_SW_OBJ", "CHANGE PROTOCOL // Pick the other path"},
    {"NH_SW_MSG", "Answer the communicator to change between Ghost Run and Stand & Fight"},
    {"NH_SW_TITLE", "NULL HORIZON // CHANGE PROTOCOL"},
    {"NH_SW_TEXT", "Your last choice is not a lock. Keep the protocol you have, or take the other one now."},
    {"NH_SW_OPT_STAY", "Keep my current protocol"},
    {"NH_SW_OPT_ESC", "Change to Ghost Run — keep running"},
    {"NH_SW_OPT_FGT", "Change to Stand & Fight"},
    {"NH_SW_RES_ESCAPE", "Ghost Run is live. Put distance between you and the sweep."},
    {"NH_SW_RES_FIGHT", "Stand & Fight is live. Hold the sector."},
    {"NH_FIN_TITLE_1", "Null Horizon: Sanctuary Gate"},
    {"NH_FIN_SUB_1", "Beyond the sweep"},
    {"NH_FIN_DESC_1", "Running and fighting both end here. Warp onward and reach a planetary Portal. That portal is the sanctuary gate."},
    {"NH_FIN_OBJ", "SANCTUARY // Reach the gate"},
    {"NH_FIN_MSG_WARP", "Warp to another star system"},
    {"NH_FIN_MSG_GATE", "Reach the planetary Portal. That is the sanctuary gate."},
    {"NH_SITE_TITLE_1", "Null Horizon: Field Structures"},
    {"NH_SITE_SUB_1", "Marks on the frontier"},
    {"NH_SITE_DESC_1", "Structures are marked on this frontier: a Subjugator wreck, an analog cache, a listening spire, a radio mast, a boundary stone, and a trade spur."},
    {"NH_SITE_OBJ", "STRUCTURES // Visit the marked sites"},
    {"NH_SITE_MSG_WRECK", "Reach the crashed freighter. It is a Subjugator wreck."},
    {"NH_SITE_MSG_RUIN", "Reach the ruin. It is an analog cache."},
    {"NH_SITE_MSG_SPIRE", "Reach the observatory. It is a listening spire."},
    {"NH_SWARM_TITLE_1", "Null Horizon: Lattice Counterattack"},
    {"NH_SWARM_SUB_1", "The Subjugator strikes back"},
    {"NH_SWARM_DESC_1", "The lattice answers the haven. Four waves come in order: flankers, a gunship wing, a harvester, then the swarm. Destroy every ship in a wave before the next one arrives."},
    {"NH_SWARM_OBJ", "COUNTERATTACK // Destroy the wave"},
    {"NH_SUBJ_MSG", "Answer the Subjugator. The only way on is to fight it."},
    {"NH_SUBJ_TITLE", "SUBJUGATOR LATTICE"},
    {"NH_SUBJ_TEXT", "You planted a haven on my sweep. I do not hate you. I index you. Recon is gone. I am coming back, heavier each time."},
    {"NH_SUBJ_OPT", "Fight the lattice back"},
    {"NH_SWARM_MSG_T2", "Wave 2: destroy the flanker wing"},
    {"NH_SWARM_MSG_T3", "Wave 3: destroy the heavy gunship wing"},
    {"NH_SWARM_MSG_T4", "Wave 4: destroy the harvester"},
    {"NH_SWARM_MSG_T5", "Wave 5: destroy the Subjugator swarm"},
    {"NH_PURSUE_TITLE_1", "Null Horizon: Slow Sweep"},
    {"NH_PURSUE_SUB_1", "It still comes"},
    {"NH_PURSUE_DESC_1", "Running does not stop the lattice. Sable calls the gap a borrowed quiet. One hunter, then a null interval, then another. Three hunters. They are slower than a fight."},
    {"NH_PURSUE_OBJ", "SLOW SWEEP // Outlast the null interval"},
    {"NH_PURSUE_MSG_1", "Null interval. The first hunter is still catching up."},
    {"NH_PURSUE_MSG_2", "Null interval. One hunter is not the whole lattice. The next is already late."},
    {"NH_PURSUE_MSG_3", "Null interval. This is the last hunter until the crew musters."},
    {"NH_EVAC_TITLE_1", "Null Horizon: Quiet Star"},
    {"NH_EVAC_SUB_1", "Leave with the crew"},
    {"NH_EVAC_DESC_1", "Sable stamps the manifest and will not write the star's name. Iris, Keel, and Vess board at the muster buoy, a radio mast. Then you warp, with one hunter still late."},
    {"NH_EVAC_OBJ", "QUIET STAR // Warp out with the crew"},
    {"NH_EVAC_MSG", "Answer the crew. All three leave with you."},
    {"NH_EVAC_IRIS_TITLE", "IRIS // ABOARD"},
    {"NH_EVAC_IRIS_TEXT", "Iris. The caches can burn. I cannot. I am aboard."},
    {"NH_EVAC_KEEL_OPT", "Bring Keel aboard"},
    {"NH_EVAC_KEEL_TITLE", "KEEL // ABOARD"},
    {"NH_EVAC_KEEL_TEXT", "Keel. I left the dock dark. If the lattice follows, it follows slow."},
    {"NH_EVAC_VESS_OPT", "Bring Vess aboard"},
    {"NH_EVAC_VESS_TITLE", "VESS // ABOARD"},
    {"NH_EVAC_VESS_TEXT", "Vess. The haven is empty. Three of us, one hull. Find us a quiet star."},
    {"NH_EVAC_WARP_OPT", "Warp out with the crew"},
    {"NH_EVAC_MSG_WARP", "Warp to a new star system with Iris, Keel, and Vess aboard"},
    {"NH_SITE_MSG_MAST", "Reach the radio mast. It is still listening."},
    {"NH_SITE_MSG_STONE", "Reach the plaque. It is a boundary stone."},
    {"NH_SITE_MSG_TRADE", "Reach the large frontier building. The crew calls it a trade spur."},
    {"NH_ORB_TITLE_1", "Null Horizon: Orbital Marks"},
    {"NH_ORB_SUB_1", "Structures off the ground"},
    {"NH_ORB_DESC_1", "Two marks sit off the ground: the system's orbital dock, and a derelict hull."},
    {"NH_ORB_OBJ", "ORBIT // Visit the marked hulls"},
    {"NH_ORB_MSG_DOCK", "Dock at the space station. It is the orbital dock."},
    {"NH_ORB_MSG_HULL", "Reach the derelict freighter. It is a dead hull."},
    {"NH_IRIS_TITLE_1", "Null Horizon: Iris"},
    {"NH_IRIS_SUB_1", "Archivist of the caches"},
    {"NH_IRIS_DESC_1", "Iris keeps the analog caches and boundary stones. Open her hail when you want the ground archives, not a route."},
    {"NH_IRIS_OBJ", "IRIS // Hear the archivist"},
    {"NH_IRIS_MSG", "Answer Iris, archivist of the caches"},
    {"NH_IRIS_TITLE", "NULL HORIZON // IRIS"},
    {"NH_IRIS_TEXT", "Iris here. The stones and caches remember what the sweep tries to erase. I will not draw you a path."},
    {"NH_KEEL_TITLE_1", "Null Horizon: Keel"},
    {"NH_KEEL_SUB_1", "Pilot of the dark docks"},
    {"NH_KEEL_DESC_1", "Keel watches stations and derelict hulls. Open this hail when you want an orbital bearing."},
    {"NH_KEEL_OBJ", "KEEL // Hear the pilot"},
    {"NH_KEEL_MSG", "Answer Keel, pilot of the dark docks"},
    {"NH_KEEL_TITLE", "NULL HORIZON // KEEL"},
    {"NH_KEEL_TEXT", "Keel. If it floats and nobody claims it, I have seen it. Orbit is a rumor, not a corridor."},
    {"NH_VESS_TITLE_1", "Null Horizon: Vess"},
    {"NH_VESS_SUB_1", "Warden of the havens"},
    {"NH_VESS_DESC_1", "Vess keeps shelters and the decision to hold or run. Open this hail when the sector itself is the question."},
    {"NH_VESS_OBJ", "VESS // Hear the warden"},
    {"NH_VESS_MSG", "Answer Vess, warden of the havens"},
    {"NH_VESS_TITLE", "NULL HORIZON // VESS"},
    {"NH_VESS_TEXT", "Vess. A haven is a place you can leave. Hold it or abandon it. I will not choose for you."},
    {"NH_EVAC_SABLE_TITLE", "SABLE // MANIFEST"},
    {"NH_EVAC_SABLE_TEXT", "Three names. One hull. I will not write the star. Ask your contact what the crew calls it. I will only write that you left."},
    {"NH_EVAC_IRIS_OPT", "Call Iris aboard"},
    {"NH_EVAC_MSG_BUOY", "Reach the radio mast. Sable calls it the muster buoy."},
    {"NH_SABLE_TITLE_1", "Null Horizon: Sable"},
    {"NH_SABLE_SUB_1", "Clerk of the margin"},
    {"NH_SABLE_DESC_1", "Sable keeps a paper margin the lattice cannot index. Open her hail when you want to know how you are filed. She will not draw a route."},
    {"NH_SABLE_OBJ", "MARGIN // Hear the clerk"},
    {"NH_SABLE_MSG", "Answer Sable, clerk of the margin"},
    {"NH_SABLE_TITLE", "SABLE // THE MARGIN"},
    {"NH_SABLE_TEXT", "Sable. I do not work for the lattice, and I do not fly your ship. I file the people it has not named. You are in the margin. That is a kindness and a warning."},
    {"NH_BORROW_MSG", "Sable is on the margin frequency."},
    {"NH_BORROW_TITLE", "SABLE // BORROWED QUIET"},
    {"NH_BORROW_TEXT", "The quiet you are standing in is borrowed. Spend it. A hunter is already late, which is not the same as gone."},
    {"NH_BORROW_OPT", "Spend the quiet"},
    {"NH_LAT2_MSG", "The lattice is rewriting your file."},
    {"NH_LAT2_TITLE", "SUBJUGATOR // REFILED"},
    {"NH_LAT2_TEXT", "Flankers are gone. I have refiled you. You are no longer a rumor."},
    {"NH_LAT2_OPT", "Stay unlisted"},
    {"NH_LAT3_MSG", "The lattice is rewriting your file again."},
    {"NH_LAT3_TITLE", "SUBJUGATOR // COST"},
    {"NH_LAT3_TEXT", "The gunships are scrap. You are costing me. I have no column for that."},
    {"NH_LAT3_OPT", "Stay unlisted"},
    {"NH_LAT4_MSG", "The lattice has lost the page."},
    {"NH_LAT4_TITLE", "SUBJUGATOR // UNLISTED"},
    {"NH_LAT4_TEXT", "The harvester is quiet. You are not in the index. I dislike that."},
    {"NH_LAT4_OPT", "Stay unlisted"},

};

static const char* lookup_builtin_nh_loc(const char* id) {
    if (!id) return NULL;
    for (size_t i = 0; i < sizeof(g_nh_loc) / sizeof(g_nh_loc[0]); ++i) {
        if (_stricmp(id, g_nh_loc[i].id) == 0) {
            return g_nh_loc[i].text;
        }
    }
    return NULL;
}

static void log_msg(const char* fmt, ...) {
    if (!g_log) return;
    EnterCriticalSection(&g_lock);
    va_list ap;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    fprintf(g_log, "\n");
    fflush(g_log);
    va_end(ap);
    LeaveCriticalSection(&g_lock);
}

static uint64_t fnv1a_upper(const char* s, size_t max_len) {
    uint64_t h = 14695981039346656037ULL;
    for (size_t i = 0; i < max_len && s[i]; ++i) {
        unsigned char c = (unsigned char)s[i];
        if (c >= 'a' && c <= 'z') c = (unsigned char)(c - 32);
        h ^= c;
        h *= 1099511628211ULL;
    }
    return h ? h : 1ULL;
}

static void insert_dialogue_id(const char* id) {
    uint64_t h = fnv1a_upper(id, 64);
    uint32_t mask = ID_HASH_CAP - 1U;
    uint32_t idx = (uint32_t)h & mask;
    for (uint32_t step = 0; step < ID_HASH_CAP; ++step) {
        uint32_t slot = (idx + step) & mask;
        if (g_id_hashes[slot] == 0ULL || g_id_hashes[slot] == h) {
            if (g_id_hashes[slot] == 0ULL) ++g_id_count;
            g_id_hashes[slot] = h;
            return;
        }
    }
}

static void save_branch_state(int mode) {
    if (!g_bin_path[0]) return;
    char path[MAX_PATH];
    snprintf(path, sizeof(path), "%snull_horizon_branch.txt", g_bin_path);
    FILE* f = fopen(path, "w");
    if (!f) return;
    if (mode == 1) {
        fprintf(f, "escape\n");
    } else if (mode == 2) {
        fprintf(f, "fight\n");
    } else {
        fprintf(f, "undecided\n");
    }
    fclose(f);
}

static int load_branch_state(void) {
    if (!g_bin_path[0]) return 0;
    char path[MAX_PATH];
    snprintf(path, sizeof(path), "%snull_horizon_branch.txt", g_bin_path);
    FILE* f = fopen(path, "r");
    if (!f) return 0;
    char line[64] = {0};
    int mode = 0;
    if (fgets(line, sizeof(line), f)) {
        if (strncmp(line, "escape", 6) == 0) {
            mode = 1;
        } else if (strncmp(line, "fight", 5) == 0) {
            mode = 2;
        }
    }
    fclose(f);
    return mode;
}

static int is_tracked_dialogue_id(const char* id) {
    if (!id || !id[0]) return 0;
    if ((id[0] == 'N' || id[0] == 'n') &&
        (id[1] == 'H' || id[1] == 'h') &&
        id[2] == '_') {
        if (GetTickCount64() - g_attach_tick > 20000ULL) {
            if (_stricmp(id, "NH_ULT_RES_ESCAPE") == 0 ||
                _stricmp(id, "NH_SW_RES_ESCAPE") == 0 ||
                strncmp(id, "NH_ESC_MSG_", 11) == 0) {
                if (InterlockedExchange(&g_branch_mode, 1) != 1) {
                    save_branch_state(1);
                    log_msg("[NullHorizon] Branch locked & persisted: ESCAPE (Ghost Run) via %s", id);
                }
            } else if (_stricmp(id, "NH_ULT_RES_FIGHT") == 0 ||
                       _stricmp(id, "NH_SW_RES_FIGHT") == 0 ||
                       strncmp(id, "NH_FGT_MSG_", 11) == 0) {
                if (InterlockedExchange(&g_branch_mode, 2) != 2) {
                    save_branch_state(2);
                    log_msg("[NullHorizon] Branch locked & persisted: FIGHT (Stand & Fight) via %s", id);
                }
            } else if (strncmp(id, "NH_ACT1_MSG_", 12) == 0) {
                if (g_branch_mode != 0 && InterlockedExchange(&g_branch_mode, 0) != 0) {
                    save_branch_state(0);
                    log_msg("[NullHorizon] Active Ultimatum detected via %s (branch reset to undecided)", id);
                }
            }
        }
        return (strncmp(id + 3, "CHAT_", 5) == 0 || strncmp(id + 3, "chat_", 5) == 0);
    }
    if (g_id_count == 0) return 0;
    uint64_t h = fnv1a_upper(id, 64);
    uint32_t mask = ID_HASH_CAP - 1U;
    uint32_t idx = (uint32_t)h & mask;
    for (uint32_t step = 0; step < ID_HASH_CAP; ++step) {
        uint64_t v = g_id_hashes[(idx + step) & mask];
        if (v == 0ULL) return 0;
        if (v == h) return 1;
    }
    return 0;
}

static void load_dialogue_ids(HMODULE self_mod) {
    char path[MAX_PATH];
    DWORD n = GetModuleFileNameA(self_mod, path, MAX_PATH);
    if (n == 0 || n >= MAX_PATH) return;
    char* slash = strrchr(path, '\\');
    if (slash) *(slash + 1) = '\0';
    snprintf(g_bin_path, sizeof(g_bin_path), "%s", path);

    char log_path[MAX_PATH];
    snprintf(log_path, sizeof(log_path), "%snull_horizon_hook.log", path);
    g_log = fopen(log_path, "w");

    int saved_branch = load_branch_state();
    if (saved_branch != 0) {
        g_branch_mode = saved_branch;
        log_msg("[NullHorizon] Restored persistent branch state: %s",
                saved_branch == 1 ? "ESCAPE (Ghost Run)" : "FIGHT (Stand & Fight)");
    }

    char ids_path[MAX_PATH];
    snprintf(ids_path, sizeof(ids_path), "%snull_horizon_dialogue_ids.txt", path);
    FILE* f = fopen(ids_path, "r");
    if (!f) {
        log_msg("[NullHorizon] Note: %s not found yet (only NH_* keys active)", ids_path);
        return;
    }
    char line[128];
    while (fgets(line, sizeof(line), f)) {
        size_t len = strlen(line);
        while (len > 0 && (line[len - 1] == '\n' || line[len - 1] == '\r' || line[len - 1] == ' ')) {
            line[--len] = '\0';
        }
        if (len > 0 && line[0] != '#') {
            insert_dialogue_id(line);
        }
    }
    fclose(f);
    log_msg("[NullHorizon] Loaded %d dialogue IDs from %s", g_id_count, ids_path);
}

static size_t json_escape(const char* src, char* dst, size_t cap) {
    size_t j = 0;
    for (size_t i = 0; src && src[i] && j + 7 < cap; ++i) {
        unsigned char c = (unsigned char)src[i];
        if (c == '"' || c == '\\') {
            dst[j++] = '\\';
            dst[j++] = (char)c;
        } else if (c == '\n') {
            dst[j++] = '\\';
            dst[j++] = 'n';
        } else if (c == '\r') {
            continue;
        } else if (c < 0x20) {
            dst[j++] = ' ';
        } else {
            dst[j++] = (char)c;
        }
    }
    dst[j] = '\0';
    return j;
}

static int json_extract_text(const char* body, char* out, size_t out_cap) {
    const char* key = strstr(body, "\"text\"");
    if (!key) return 0;
    const char* colon = strchr(key + 6, ':');
    if (!colon) return 0;
    const char* q = strchr(colon + 1, '"');
    if (!q) return 0;
    ++q;
    size_t j = 0;
    while (*q && *q != '"' && j + 1 < out_cap) {
        if (*q == '\\' && q[1]) {
            ++q;
            if (*q == 'n') out[j++] = '\n';
            else if (*q == 'r') {}
            else if (*q == 't') out[j++] = ' ';
            else out[j++] = *q;
        } else {
            out[j++] = *q;
        }
        ++q;
    }
    out[j] = '\0';
    return j > 0;
}

static int query_ai_server(const char* loc_id, const char* orig_text, char* out_buf, size_t out_cap) {
    if (InterlockedCompareExchange(&g_wsa_ready, 1, 0) == 0) {
        WSADATA wsa;
        if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
            InterlockedExchange(&g_wsa_ready, 0);
            return 0;
        }
    }
    SOCKET s = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (s == INVALID_SOCKET) return 0;

    DWORD timeout_ms = 7000;
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&timeout_ms, sizeof(timeout_ms));
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, (const char*)&timeout_ms, sizeof(timeout_ms));

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(AI_SERVER_PORT);
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);

    if (connect(s, (struct sockaddr*)&addr, sizeof(addr)) != 0) {
        closesocket(s);
        return 0;
    }

    char esc_id[160];
    char esc_orig[1200];
    json_escape(loc_id, esc_id, sizeof(esc_id));
    json_escape(orig_text, esc_orig, sizeof(esc_orig));

    char json_payload[1536];
    LONG act = g_current_act;
    LONG bmode = g_branch_mode;
    const char* branch_str = (bmode == 1) ? "escape" : ((bmode == 2) ? "fight" : "undecided");
    int jlen = snprintf(
        json_payload, sizeof(json_payload),
        "{\"loc_id\":\"%s\",\"orig_text\":\"%s\",\"act\":%ld,\"branch\":\"%s\"}",
        esc_id, esc_orig, (long)act, branch_str
    );
    if (jlen <= 0 || (size_t)jlen >= sizeof(json_payload)) {
        closesocket(s);
        return 0;
    }

    char req_buf[2048];
    int rlen = snprintf(
        req_buf, sizeof(req_buf),
        "POST /rewrite HTTP/1.1\r\n"
        "Host: 127.0.0.1:%d\r\n"
        "Content-Type: application/json\r\n"
        "Content-Length: %d\r\n"
        "Connection: close\r\n\r\n%s",
        AI_SERVER_PORT, jlen, json_payload
    );
    if (rlen <= 0 || send(s, req_buf, rlen, 0) <= 0) {
        closesocket(s);
        return 0;
    }

    char resp[4096];
    int total = 0;
    while (total + 1 < (int)sizeof(resp)) {
        int got = recv(s, resp + total, (int)sizeof(resp) - 1 - total, 0);
        if (got <= 0) break;
        total += got;
    }
    resp[total] = '\0';
    closesocket(s);

    const char* body = strstr(resp, "\r\n\r\n");
    if (!body) return 0;
    return json_extract_text(body + 4, out_buf, out_cap);
}

static const char* maybe_rewrite_dialogue(const char* loc_id, const char* orig_res) {
    if (!loc_id || !loc_id[0] || !orig_res) return orig_res;
    if ((loc_id[0] == 'N' || loc_id[0] == 'n') &&
        (loc_id[1] == 'H' || loc_id[1] == 'h') &&
        loc_id[2] == '_') {
        const char* builtin = lookup_builtin_nh_loc(loc_id);
        if (builtin && (!orig_res[0] || _stricmp(orig_res, loc_id) == 0 || strstr(orig_res, "NOT TRANSLATED") != NULL)) {
            orig_res = builtin;
        }
    }
    if (!is_tracked_dialogue_id(loc_id)) {
        return orig_res;
    }
    /* Skip UI templates/substitutions containing %NAME% / %TECHCATEGORY% or shop menus */
    if (strchr(orig_res, '%') != NULL ||
        strncmp(loc_id, "ALL_TECHSHOP_", 13) == 0) {
        return orig_res;
    }

    LONG act = g_current_act;
    LONG bmode = g_branch_mode;
    uint64_t kh = fnv1a_upper(loc_id, 64) ^ (fnv1a_upper(orig_res, 512) << 1) ^ ((uint64_t)(act * 8 + bmode) * 0x9E3779B97F4A7C15ULL);
    EnterCriticalSection(&g_lock);
    for (uint32_t i = 0; i < CACHE_SLOTS; ++i) {
        if (g_cache[i].key_hash == kh && g_cache[i].text[0]) {
            g_cache[i].seq = g_cache_seq++;
            const char* hit = g_cache[i].text;
            LeaveCriticalSection(&g_lock);
            return hit;
        }
    }
    LeaveCriticalSection(&g_lock);

    char rewritten[MAX_TEXT_BYTES];
    if (!query_ai_server(loc_id, orig_res, rewritten, sizeof(rewritten))) {
        return orig_res;
    }

    EnterCriticalSection(&g_lock);
    uint32_t victim = 0;
    uint32_t best_seq = 0xFFFFFFFFU;
    for (uint32_t i = 0; i < CACHE_SLOTS; ++i) {
        if (g_cache[i].key_hash == 0ULL || g_cache[i].key_hash == kh) {
            victim = i;
            break;
        }
        if (g_cache[i].seq < best_seq) {
            best_seq = g_cache[i].seq;
            victim = i;
        }
    }
    g_cache[victim].key_hash = kh;
    g_cache[victim].seq = g_cache_seq++;
    snprintf(g_cache[victim].text, MAX_TEXT_BYTES, "%s", rewritten);
    const char* out = g_cache[victim].text;
    LeaveCriticalSection(&g_lock);

    log_msg("[Rewrite] %s -> %.96s", loc_id, out);
    return out;
}

static const char* Detour_GetText(void* lang_mgr, const char* fixed_id) {
    const char* res = g_orig_gettext(lang_mgr, fixed_id);
    if (g_in_hook) return res;
    g_in_hook = 1;
    const char* out = maybe_rewrite_dialogue(fixed_id, res);
    g_in_hook = 0;
    return out;
}

static const char* Detour_GetTextCStr(void* lang_mgr, const char* id, const char* fallback) {
    const char* res = g_orig_gettext_cstr(lang_mgr, id, fallback);
    if (g_in_hook) return res;
    g_in_hook = 1;
    const char* out = maybe_rewrite_dialogue(id, res);
    g_in_hook = 0;
    return out;
}

/* Allocate a RWX stub page within +/-1.5 GB of target so 5-byte E9 rel32 jumps work on Proton */
static uint8_t* alloc_near_page(uintptr_t target) {
    SYSTEM_INFO si;
    GetSystemInfo(&si);
    uint8_t* p = NULL;
    const uintptr_t step = 0x10000ULL;
    const uintptr_t max_dist = 0x50000000ULL;
    uintptr_t start = (target & ~(step - 1ULL));
    for (uintptr_t off = step; off < max_dist; off += step) {
        if (start > off) {
            p = (uint8_t*)VirtualAlloc((void*)(start - off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
            if (p) return p;
        }
        p = (uint8_t*)VirtualAlloc((void*)(start + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
        if (p) return p;
    }
    return NULL;
}

static void write_abs_jmp(uint8_t* at, uintptr_t dst) {
    at[0] = 0xFF;
    at[1] = 0x25;
    *(uint32_t*)(at + 2) = 0;
    *(uint64_t*)(at + 6) = (uint64_t)dst;
}

static int install_hook(
    uintptr_t target_addr,
    const uint8_t* expected_bytes,
    size_t stolen_len,
    uintptr_t detour_addr,
    void** out_trampoline
) {
    MEMORY_BASIC_INFORMATION mbi;
    if (!VirtualQuery((LPCVOID)target_addr, &mbi, sizeof(mbi)) ||
        mbi.State != MEM_COMMIT ||
        (uintptr_t)mbi.BaseAddress + mbi.RegionSize < target_addr + stolen_len) {
        log_msg("[Hook] Unmapped address 0x%llx", (unsigned long long)target_addr);
        return 0;
    }

    uint8_t* target = (uint8_t*)target_addr;
    if (memcmp(target, expected_bytes, stolen_len) != 0) {
        log_msg("[Hook] Signature mismatch at 0x%llx (update RVAs for this NMS patch!)", (unsigned long long)target_addr);
        return 0;
    }

    uint8_t* page = alloc_near_page(target_addr);
    if (!page) {
        log_msg("[Hook] Failed alloc_near_page for 0x%llx", (unsigned long long)target_addr);
        return 0;
    }

    /* +0: relay stub jumping to detour_addr */
    uint8_t* relay = page;
    write_abs_jmp(relay, detour_addr);

    /* +32: original stolen instructions + jump back to target + stolen_len */
    uint8_t* tramp = page + 32;
    memcpy(tramp, target, stolen_len);
    write_abs_jmp(tramp + stolen_len, target_addr + stolen_len);

    int64_t rel = (int64_t)(uintptr_t)relay - (int64_t)(target_addr + 5);
    if (rel < INT32_MIN || rel > INT32_MAX) {
        log_msg("[Hook] Relative jump overflow for 0x%llx", (unsigned long long)target_addr);
        return 0;
    }

    DWORD old_prot = 0;
    if (!VirtualProtect(target, stolen_len, PAGE_EXECUTE_READWRITE, &old_prot)) {
        log_msg("[Hook] VirtualProtect failed at 0x%llx", (unsigned long long)target_addr);
        return 0;
    }
    target[0] = 0xE9;
    *(int32_t*)(target + 1) = (int32_t)rel;
    for (size_t i = 5; i < stolen_len; ++i) target[i] = 0x90;
    VirtualProtect(target, stolen_len, old_prot, &old_prot);
    FlushInstructionCache(GetCurrentProcess(), target, stolen_len);

    *out_trampoline = (void*)tramp;
    return 1;
}

static int is_nms_host_process(uintptr_t base, uint32_t* out_image_size) {
    char exe_path[MAX_PATH];
    DWORD len = GetModuleFileNameA(NULL, exe_path, MAX_PATH);
    if (len == 0 || len >= MAX_PATH) return 0;
    const char* name = strrchr(exe_path, '\\');
    name = name ? (name + 1) : exe_path;
    int is_nms = (_stricmp(name, "NMS.exe") == 0);

    const IMAGE_DOS_HEADER* dos = (const IMAGE_DOS_HEADER*)base;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return 0;
    const IMAGE_NT_HEADERS64* nt = (const IMAGE_NT_HEADERS64*)(base + (uintptr_t)dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return 0;
    *out_image_size = nt->OptionalHeader.SizeOfImage;
    return is_nms && (*out_image_size > 0x3000000U);
}

static DWORD WINAPI init_thread(LPVOID param) {
    HMODULE self_mod = (HMODULE)param;
    uintptr_t base = (uintptr_t)GetModuleHandleA(NULL);
    uint32_t img_sz = 0;
    if (!is_nms_host_process(base, &img_sz)) {
        return 0;
    }
    g_attach_tick = GetTickCount64();
    load_dialogue_ids(self_mod);
    log_msg("[NullHorizon] Attached! NMS.exe base=0x%llx SizeOfImage=0x%lx",
            (unsigned long long)base, (unsigned long)img_sz);

    /* 0x2c493b0: mov [rsp+10h], rsi; push rdi; sub rsp, 20h (10 bytes, zero RIP-rel) */
    const uint8_t sig_gt[10] = {0x48, 0x89, 0x74, 0x24, 0x10, 0x57, 0x48, 0x83, 0xEC, 0x20};
    /* 0x2c49580: mov [rsp+10h], rbp; mov [rsp+18h], rsi; push rdi; sub rsp, 40h (15 bytes, zero RIP-rel) */
    const uint8_t sig_gtc[15] = {0x48, 0x89, 0x6C, 0x24, 0x10, 0x48, 0x89, 0x74, 0x24, 0x18, 0x57, 0x48, 0x83, 0xEC, 0x40};

    int ok1 = install_hook(base + RVA_GETTEXT, sig_gt, sizeof(sig_gt), (uintptr_t)Detour_GetText, (void**)&g_orig_gettext);
    int ok2 = install_hook(base + RVA_GETTEXT_CSTR, sig_gtc, sizeof(sig_gtc), (uintptr_t)Detour_GetTextCStr, (void**)&g_orig_gettext_cstr);
    log_msg("[NullHorizon] Hooks installed: GetText=%d GetTextCStr=%d", ok1, ok2);
    return 0;
}

static void ensure_real_xinput(void) {
    if (g_real_xinput) return;
    char sysdir[MAX_PATH];
    char dllpath[MAX_PATH];
    if (GetSystemDirectoryA(sysdir, MAX_PATH) > 0) {
        snprintf(dllpath, sizeof(dllpath), "%s\\xinput9_1_0.dll", sysdir);
        g_real_xinput = LoadLibraryA(dllpath);
        if (!g_real_xinput) {
            snprintf(dllpath, sizeof(dllpath), "%s\\xinput1_4.dll", sysdir);
            g_real_xinput = LoadLibraryA(dllpath);
        }
    }
    if (!g_real_xinput) g_real_xinput = LoadLibraryA("C:\\windows\\system32\\xinput9_1_0.dll");
    if (g_real_xinput) {
        g_orig_get_state = (PFN_XInputGetState)GetProcAddress(g_real_xinput, "XInputGetState");
        g_orig_set_state = (PFN_XInputSetState)GetProcAddress(g_real_xinput, "XInputSetState");
        g_orig_get_caps  = (PFN_XInputGetCapabilities)GetProcAddress(g_real_xinput, "XInputGetCapabilities");
    }
}

DWORD WINAPI XInputGetState(DWORD dwUserIndex, void* pState) {
    ensure_real_xinput();
    return g_orig_get_state ? g_orig_get_state(dwUserIndex, pState) : ERROR_DEVICE_NOT_CONNECTED;
}

DWORD WINAPI XInputSetState(DWORD dwUserIndex, void* pVibration) {
    ensure_real_xinput();
    return g_orig_set_state ? g_orig_set_state(dwUserIndex, pVibration) : ERROR_DEVICE_NOT_CONNECTED;
}

DWORD WINAPI XInputGetCapabilities(DWORD dwUserIndex, DWORD dwFlags, void* pCapabilities) {
    ensure_real_xinput();
    return g_orig_get_caps ? g_orig_get_caps(dwUserIndex, dwFlags, pCapabilities) : ERROR_DEVICE_NOT_CONNECTED;
}

BOOL WINAPI DllMain(HINSTANCE hinstDLL, DWORD fdwReason, LPVOID lpvReserved) {
    (void)lpvReserved;
    if (fdwReason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinstDLL);
        if (InterlockedCompareExchange(&g_initialized, 1, 0) == 0) {
            InitializeCriticalSection(&g_lock);
            HANDLE th = CreateThread(NULL, 0, init_thread, hinstDLL, 0, NULL);
            if (th) CloseHandle(th);
        }
    } else if (fdwReason == DLL_PROCESS_DETACH) {
        if (g_log) {
            fclose(g_log);
            g_log = NULL;
        }
    }
    return TRUE;
}
