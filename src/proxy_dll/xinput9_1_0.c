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

/*
 * GetText and GetTextCStr are found in the running NMS.exe. The patterns
 * below matched once each on Steam build 27085133, at RVA 0x2c4d3d0 and
 * 0x2c4d5a0. Four bytes of the RIP displacement are ignored. The inhabited
 * system race draw matched once at RVA 0x135a9a7 and is widened to four.
 * The fourth result stays 3, the next value in that same draw. The lifeform
 * switch that only accepted 0, 1, and 2 is given a fourth branch, and the
 * next lifeform name it asks for is returned as Kobold. The boot phase that
 * enters the "modded version" warning is advanced past that warning. Zero
 * matches or more than one match is logged and skipped.
 */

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
/* Set by the lifeform switch when this system is the fourth people. The next
   race-name lookup then comes back as Kobold, and the flag clears. */
static volatile uint8_t g_name_kobold = 0;
static int g_name_left = 0;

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
    {"NH_ACT1_TITLE_1", "Null Horizon: Run or fight"},
    {"NH_ACT1_SUB_1", "They already know this system"},
    {"NH_ACT1_DESC_1", "Get to your ship and take the call. You can run, or you can stay and fight, and you can switch later. You start alone. Iris is at a ruin, Keel is at a wreck, and Vess is in a shelter. They only come if you ask."},
    {"NH_ACT1_OBJ", "Answer the call"},
    {"NH_ACT1_MSG_COMMS", "Get in your ship and take the call. You're on your own for now."},
    {"NH_ACT1_OSD_COMMS", "Incoming call"},
    {"NH_ULT_TITLE", "Run or fight"},
    {"NH_ULT_TEXT", "They've got this system. You can run, or you can fight. You can change your mind later. Iris, Keel, and Vess aren't with you until you find them and ask."},
    {"NH_ULT_OPT_ESCAPE", "I'm running"},
    {"NH_ULT_OPT_FIGHT", "I'm staying to fight"},
    {"NH_ULT_RES_ESCAPE", "Alright. You're running. They'll still send someone, just slower. Find Iris, Keel, and Vess yourself."},
    {"NH_ULT_RES_FIGHT", "Alright. You're fighting. Shoot the first hunters. Iris, Keel, and Vess still have to be found."},
    {"NH_ESC_TITLE_1", "Null Horizon: Ghost Run"},
    {"NH_ESC_SUB_1", "Keep moving"},
    {"NH_ESC_DESC_1", "You're running. A hunter still shows up now and then, with a long quiet between them. Iris is at a ruin, Keel is at a crashed freighter, and Vess is inside a shelter. Ask them. When they're with you, leave for a new system. The crew calls that one a quiet star."},
    {"NH_ESC_OBJ", "Run, then leave with whoever came"},
    {"NH_ESC_MSG_WARP", "Open the galaxy map and warp to another system"},
    {"NH_ESC_MSG_SHELTER", "Find a shelter and get inside"},
    {"NH_ESC_MSG_STATION", "Dock at the space station"},
    {"NH_FGT_TITLE_1", "Null Horizon: Stand and fight"},
    {"NH_FGT_SUB_1", "Hold this place"},
    {"NH_FGT_DESC_1", "You're fighting. Kill the hunters, go to a monolith, and put down a base. After that they come back harder, and you have to wipe each wave. Iris, Keel, and Vess still aren't with you until you ask them."},
    {"NH_FGT_OBJ", "Clear the hunters and hold the sector"},
    {"NH_FGT_MSG_COMBAT", "Destroy the hunters"},
    {"NH_FGT_MSG_MONO", "Find a monolith and use it"},
    {"NH_FGT_MSG_BASE", "Place a base computer, or any base part"},
    {"NH_SURVEY_OSD", "Signal"},
    {"NH_SURVEY_HUD", "Null Horizon sweep"},
    {"NH_SW_TITLE_1", "Null Horizon: Change Protocol"},
    {"NH_SW_SUB_1", "Switch whenever you want"},
    {"NH_SW_DESC_1", "Open this from the log when you want to switch between running and fighting. Pick Close this, or press back, and the call ends."},
    {"NH_SW_OBJ", "Switch, or close the call"},
    {"NH_SW_MSG", "The call closes when you pick Close this."},
    {"NH_SW_TITLE", "Change your mind"},
    {"NH_SW_TEXT", "You can switch. Run, or stay and fight. Close this when you're done."},
    {"NH_SW_OPT_STAY", "Close this"},
    {"NH_SW_OPT_ESC", "I'm running"},
    {"NH_SW_OPT_FGT", "I'm fighting"},
    {"NH_SW_RES_ESCAPE", "You're running. Close this call."},
    {"NH_SW_RES_FIGHT", "You're fighting. Close this call."},
    {"NH_FIN_TITLE_1", "Null Horizon: The gate"},
    {"NH_FIN_SUB_1", "Last stop"},
    {"NH_FIN_DESC_1", "Running and fighting both end here. Warp on, then find a portal. That portal is the gate."},
    {"NH_FIN_OBJ", "Reach the portal"},
    {"NH_FIN_MSG_WARP", "Warp to another system"},
    {"NH_FIN_MSG_GATE", "Get to the portal. That's the gate."},
    {"NH_SITE_TITLE_1", "Null Horizon: Other places"},
    {"NH_SITE_SUB_1", "Optional stops"},
    {"NH_SITE_DESC_1", "Optional. A wreck, a ruin, an observatory, a radio tower, a plaque, and a big building. None of this is the main job."},
    {"NH_SITE_OBJ", "Visit the marked places"},
    {"NH_SITE_MSG_WRECK", "Get to the crashed freighter."},
    {"NH_SITE_MSG_RUIN", "Get to the ruin."},
    {"NH_SITE_MSG_SPIRE", "Get to the observatory."},
    {"NH_SWARM_TITLE_1", "Null Horizon: They're coming back"},
    {"NH_SWARM_SUB_1", "Four waves"},
    {"NH_SWARM_DESC_1", "You put a base down, so they answer. Four waves: flankers, gunships, a harvester, then the swarm. Kill the wave you're on before the next one shows."},
    {"NH_SWARM_OBJ", "Destroy this wave"},
    {"NH_SUBJ_MSG", "Take the call. They're not done."},
    {"NH_SUBJ_TITLE", "The sweep"},
    {"NH_SUBJ_TEXT", "You built on my sweep. I don't hate you. I've got you on a list. The scouts are gone. I'm coming back, and it gets worse each time."},
    {"NH_SUBJ_OPT", "Then come on"},
    {"NH_SWARM_MSG_T2", "Wave 2. Kill the flankers."},
    {"NH_SWARM_MSG_T3", "Wave 3. Kill the gunships."},
    {"NH_SWARM_MSG_T4", "Wave 4. Kill the harvester."},
    {"NH_SWARM_MSG_T5", "Wave 5. Kill the swarm."},
    {"NH_PURSUE_TITLE_1", "Null Horizon: Slow sweep"},
    {"NH_PURSUE_SUB_1", "They still come"},
    {"NH_PURSUE_DESC_1", "Running doesn't stop them. Sable calls the gap a borrowed quiet. One hunter, then a null interval, then another. Three of them. Slower than a fight."},
    {"NH_PURSUE_OBJ", "Wait out the gap"},
    {"NH_PURSUE_MSG_1", "Null interval. The first hunter hasn't caught up."},
    {"NH_PURSUE_MSG_2", "Null interval. That was one ship. The next one is late."},
    {"NH_PURSUE_MSG_3", "Null interval. Last hunter before you have to leave."},
    {"NH_EVAC_TITLE_1", "Null Horizon: Quiet star"},
    {"NH_EVAC_SUB_1", "Leave together"},
    {"NH_EVAC_DESC_1", "This call is only for the people who said yes. If someone never joined, they're still out there. Then you warp, and one hunter is still late."},
    {"NH_EVAC_OBJ", "Leave with whoever joined"},
    {"NH_EVAC_MSG", "Take the call. Whoever talks stays on it the whole time."},
    {"NH_EVAC_IRIS_TITLE", "Iris"},
    {"NH_EVAC_IRIS_TEXT", "Iris. The caches can burn. I cannot. I joined you, so I'm aboard."},
    {"NH_EVAC_KEEL_OPT", "Keel, you're with me"},
    {"NH_EVAC_KEEL_TITLE", "Keel"},
    {"NH_EVAC_KEEL_TEXT", "Keel. I joined you. I left the dock dark. If they follow, they'll be slow."},
    {"NH_EVAC_VESS_OPT", "Vess, you're with me"},
    {"NH_EVAC_VESS_TITLE", "Vess"},
    {"NH_EVAC_VESS_TEXT", "Vess. I joined you. The shelter's empty. Find us a quiet star."},
    {"NH_EVAC_WARP_OPT", "Warp out"},
    {"NH_EVAC_MSG_WARP", "Warp to a new system with the people who joined"},
    {"NH_SITE_MSG_MAST", "Get to the radio tower."},
    {"NH_SITE_MSG_STONE", "Get to the plaque."},
    {"NH_SITE_MSG_TRADE", "Get to the big building."},
    {"NH_ORB_TITLE_1", "Null Horizon: Off the ground"},
    {"NH_ORB_SUB_1", "A station and a dead hull"},
    {"NH_ORB_DESC_1", "Optional. Dock at the station, then visit a derelict freighter."},
    {"NH_ORB_OBJ", "Visit the station and the hull"},
    {"NH_ORB_MSG_DOCK", "Dock at the space station."},
    {"NH_ORB_MSG_HULL", "Get to the derelict freighter."},
    {"NH_IRIS_TITLE_1", "Null Horizon: Find Iris"},
    {"NH_IRIS_SUB_1", "She's at a ruin"},
    {"NH_IRIS_DESC_1", "Iris hasn't joined you. She's at a ruin. Ask her. Her glasswing stays on the call the whole time. Hatch the egg and summon her from the companion register."},
    {"NH_IRIS_OBJ", "Find Iris and ask"},
    {"NH_IRIS_MSG", "Iris isn't with you. Get to the ruin and ask."},
    {"NH_IRIS_TITLE", "Iris"},
    {"NH_IRIS_TEXT", "I'm Iris. I'm not on your ship. I've been at this ruin. Ask, and I'll come. The glasswing is me."},
    {"NH_KEEL_TITLE_1", "Null Horizon: Find Keel"},
    {"NH_KEEL_SUB_1", "He's at a wreck"},
    {"NH_KEEL_DESC_1", "Keel hasn't joined you. He's at a crashed freighter. Ask him. His bird stays on the call the whole time. Hatch the egg and summon him from the companion register."},
    {"NH_KEEL_OBJ", "Find Keel and ask"},
    {"NH_KEEL_MSG", "Keel isn't with you. Get to the crashed freighter and ask."},
    {"NH_KEEL_TITLE", "Keel"},
    {"NH_KEEL_TEXT", "I'm Keel. I'm not on your ship. I've been at this wreck. Ask, and I'll come. The bird is me."},
    {"NH_VESS_TITLE_1", "Null Horizon: Find Vess"},
    {"NH_VESS_SUB_1", "She's in a shelter"},
    {"NH_VESS_DESC_1", "Vess hasn't joined you. She's inside a shelter. Ask her. Her crab stays on the call the whole time. Hatch the egg and summon her from the companion register."},
    {"NH_VESS_OBJ", "Find Vess and ask"},
    {"NH_VESS_MSG", "Vess isn't with you. Go inside the shelter and ask."},
    {"NH_VESS_TITLE", "Vess"},
    {"NH_VESS_TEXT", "I'm Vess. I'm not on your ship. I've been in this shelter. Ask, and I'll come. The crab is me."},
    {"NH_EVAC_SABLE_TITLE", "Sable"},
    {"NH_EVAC_SABLE_TEXT", "I only write down the names that joined. If someone's missing, the list is short. You can still go. I won't name the star."},
    {"NH_EVAC_IRIS_OPT", "Iris, you're with me"},
    {"NH_EVAC_MSG_BUOY", "Get to the radio mast. That's the muster point."},
    {"NH_SABLE_TITLE_1", "Null Horizon: Sable"},
    {"NH_SABLE_SUB_1", "She stays here"},
    {"NH_SABLE_DESC_1", "Sable isn't coming with you. She keeps a list of people the sweep hasn't named. Your people are Iris, Keel, and Vess, and you have to go find them."},
    {"NH_SABLE_OBJ", "Sable isn't crew"},
    {"NH_SABLE_MSG", "Talk to Sable. She won't hand the others over."},
    {"NH_SABLE_TITLE", "Sable"},
    {"NH_SABLE_TEXT", "I'm Sable. I'm not coming with you. I write down people the sweep hasn't named. Iris, Keel, and Vess aren't mine to give. Go ask them."},
    {"NH_BORROW_MSG", "Sable's on the line."},
    {"NH_BORROW_TITLE", "Sable"},
    {"NH_BORROW_TEXT", "This quiet is borrowed. Use it. A hunter is late. Late isn't gone."},
    {"NH_BORROW_OPT", "I'll use it"},
    {"NH_LAT2_MSG", "They're updating your file."},
    {"NH_LAT2_TITLE", "Filed again"},
    {"NH_LAT2_TEXT", "The flankers are gone. I filed you again. You are no longer a rumor."},
    {"NH_LAT2_OPT", "Fine"},
    {"NH_LAT3_MSG", "Another update."},
    {"NH_LAT3_TITLE", "This is costing them"},
    {"NH_LAT3_TEXT", "The gunships are scrap. You're costing me, and I don't have a column for that."},
    {"NH_LAT3_OPT", "Fine"},
    {"NH_LAT4_MSG", "They lost the page."},
    {"NH_LAT4_TITLE", "Not on the list"},
    {"NH_LAT4_TEXT", "The harvester's quiet. You're not in the index. I don't like that."},
    {"NH_LAT4_OPT", "Good"},

    {"NH_CREW_TITLE_1", "Null Horizon: You start alone"},
    {"NH_CREW_SUB_1", "Go find them"},
    {"NH_CREW_DESC_1", "You start alone. Iris is at a ruin. Keel is at a crashed freighter. Vess is inside a shelter. Open this and I'll send you to them. They aren't with you until they say yes."},
    {"NH_CREW_OBJ", "Find the three and ask"},
    {"NH_CREW_MSG", "Open this when you want to go find them."},
    {"NH_CREW_TITLE", "You start alone"},
    {"NH_CREW_TEXT", "I'm not handing you Iris, Keel, or Vess. Iris is at a ruin. Keel is at a crashed freighter. Vess is in a shelter. Go ask each of them. If one already talked and didn't join, I can send you back."},
    {"NH_CREW_OPT", "Send me to them"},
    {"NH_CREW_HOW_TITLE", "Ask them"},
    {"NH_CREW_HOW_TEXT", "If they say yes, they join. You'll see their animal for the whole call. Hatch the egg and summon them from the companion register. That's them, walking with you."},
    {"NH_CREW_HOW_OPT", "I'll go ask"},
    {"NH_LEDGER_TITLE_1", "Null Horizon: Two stops"},
    {"NH_LEDGER_SUB_1", "A stone, then a spire"},
    {"NH_LEDGER_DESC_1", "Optional. A plaque, then an observatory. This isn't the main job. The main job is still the sweep, and finding the three."},
    {"NH_LEDGER_OBJ", "Visit the plaque and the observatory"},
    {"NH_LEDGER_MSG_STONE", "Get to the plaque."},
    {"NH_LEDGER_MSG_SPIRE", "Get to the observatory."},
    {"NH_VIGIL_TITLE_1", "Null Horizon: Hold a shelter"},
    {"NH_VIGIL_SUB_1", "Just the building"},
    {"NH_VIGIL_DESC_1", "Optional. Go inside a shelter and wait. Vess herself only joins if you find her and ask."},
    {"NH_VIGIL_OBJ", "Wait inside a shelter"},
    {"NH_VIGIL_MSG_DOOR", "Find a shelter and go inside."},
    {"NH_VIGIL_MSG_QUIET", "Stay a minute."},
    {"NH_MONO_TITLE_1", "Null Horizon: A monolith"},
    {"NH_MONO_SUB_1", "You don't have to read it"},
    {"NH_MONO_DESC_1", "Optional. Visit a monolith. Keel only joins if you find him and ask."},
    {"NH_MONO_OBJ", "Reach a monolith"},
    {"NH_MONO_MSG", "Get to a monolith. Read it or don't."},
    {"NH_SCOUT_TITLE_1", "Null Horizon: One ship"},
    {"NH_SCOUT_SUB_1", "You can ignore it"},
    {"NH_SCOUT_DESC_1", "Optional. One of their ships shows up. You don't have to kill it."},
    {"NH_SCOUT_OBJ", "Outlast the one ship"},
    {"NH_IRIS_OPT", "Join my crew"},
    {"NH_IRIS_JOIN_TITLE", "Iris is coming"},
    {"NH_IRIS_JOIN_TEXT", "I'll come. Hatch the glasswing egg and summon me. I'll walk with you. Keel and Vess are still out there."},
    {"NH_IRIS_JOIN_OPT", "Iris is with me"},
    {"NH_KEEL_OPT", "Join my crew"},
    {"NH_KEEL_JOIN_TITLE", "Keel is coming"},
    {"NH_KEEL_JOIN_TEXT", "I'll come. Hatch the egg and summon me. I'll walk with you. Iris and Vess are still out there."},
    {"NH_KEEL_JOIN_OPT", "Keel is with me"},
    {"NH_VESS_OPT", "Join my crew"},
    {"NH_VESS_JOIN_TITLE", "Vess is coming"},
    {"NH_VESS_JOIN_TEXT", "I'll come. Hatch the egg and summon me. I'll walk with you. Iris and Keel are still out there."},
    {"NH_VESS_JOIN_OPT", "Vess is with me"},
    {"NH_TOWN_TITLE_1", "Null Horizon: The settlement"},
    {"NH_TOWN_SUB_1", "People live here"},
    {"NH_TOWN_DESC_1", "Optional. Go to a planetary settlement. People and animals should be in the square while you're there."},
    {"NH_TOWN_OBJ", "Walk through the settlement"},
    {"NH_TOWN_MSG", "Get to the settlement."},
    {"NH_TOWN_TITLE", "We live here"},
    {"NH_TOWN_TEXT", "We live here. It looks empty from the air. It isn't. We're not your crew."},
    {"NH_TOWN_OPT", "Alright"},
    {"NH_TOWN_STAY", "Stay in the square a bit. You'll see us."},
    {"NH_SABLE_SIDE_OPT", "What else is there?"},
    {"NH_SABLE_SIDE_TITLE", "Other marks"},
    {"NH_SABLE_SIDE_TEXT", "Those are optional. The actual story is the sweep, and the three people you still have to find."},
    {"NH_SABLE_SIDE_DONE", "Got it"},
    {"NH_SABLE_CLOSE", "I'll find them myself"},
    {"NH_SW_CLOSE", "Close the call"},
    {"NH_SHIP_TITLE_1", "Null Horizon: The ship"},
    {"NH_SHIP_SUB_1", "It wants you to stay"},
    {"NH_SHIP_DESC_1", "After every warp the ship calls. It wants you to stand in this solar system. It gets meaner every time you leave."},
    {"NH_SHIP_OBJ", "The ship calls after each warp"},
    {"NH_SHIP_MSG", "The ship goes quiet until you warp."},
    {"NH_SHIP_WHO", "Ship"},
    {"NH_SHIP_HANG", "Hang up"},
    {"NH_SHIP_X1", "Oh, you warped. Cute. You can stand in this solar system. I checked. Every warp you spend running makes the next one worse, and you just paid the first bit. Stay and fight, or jump again and let me enjoy being right."},
    {"NH_SHIP_X2", "Second jump. The last system would have held. You can stand in this solar system too. The longer you wait, the meaner they get. I'm not angry. I'm keeping score, and the score is unkind."},
    {"NH_SHIP_X3", "Three warps. You could have planted your feet in any of them. You can stand in this solar system, the one actually under you. Leave, and the next welcome is worse because you waited. I'll still be here. Unfortunately."},
    {"NH_SHIP_X4", "I did the math while you were being brave with the hyperdrive. Every warp adds a tooth. You can stand in this solar system. The next one will not be kinder, because you waited. Stand your ground, or give me another chance to say I told you so."},
    {"NH_SHIP_X5", "Still flying. Adorable. You can stand in this solar system. You won't. Every warp you wait, the next system gets worse, and I get meaner, which is the only part of this I like. Hang up and fight, or hang up and run. I will not be nicer."},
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

static int http_post(const char* path, const char* json_payload, int jlen, char* out_buf, size_t out_cap) {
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

    char req_buf[2400];
    int rlen = snprintf(
        req_buf, sizeof(req_buf),
        "POST %s HTTP/1.1\r\n"
        "Host: 127.0.0.1:%d\r\n"
        "Content-Type: application/json\r\n"
        "Content-Length: %d\r\n"
        "Connection: close\r\n\r\n%s",
        path, AI_SERVER_PORT, jlen, json_payload
    );
    if (rlen <= 0 || (size_t)rlen >= sizeof(req_buf) || send(s, req_buf, rlen, 0) <= 0) {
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

static int query_ai_server(const char* loc_id, const char* orig_text, char* out_buf, size_t out_cap) {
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
    if (jlen <= 0 || (size_t)jlen >= sizeof(json_payload)) return 0;
    return http_post("/rewrite", json_payload, jlen, out_buf, out_cap);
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


static int exact_people_name(const char* text) {
    if (!text) return 0;
    return strcmp(text, "Gek") == 0
        || strcmp(text, "Korvax") == 0
        || strcmp(text, "Vy'keen") == 0
        || strcmp(text, "Vy\xe2\x80\x99keen") == 0
        || strcmp(text, "Robot") == 0
        || strcmp(text, "Robots") == 0
        || strcmp(text, "Diplomat") == 0
        || strcmp(text, "Diplomats") == 0;
}

static const char* kobold_people_name(const char* text) {
    if (!g_name_kobold) return text;
    if (g_name_left <= 0) g_name_left = 32;
    g_name_left--;
    if (exact_people_name(text)) {
        g_name_kobold = 0;
        g_name_left = 0;
        return "Kobold";
    }
    if (g_name_left == 0) g_name_kobold = 0;
    return text;
}

static const char* Detour_GetText(void* lang_mgr, const char* fixed_id) {
    const char* res = g_orig_gettext(lang_mgr, fixed_id);
    res = kobold_people_name(res);
    if (g_in_hook) return res;
    g_in_hook = 1;
    const char* out = maybe_rewrite_dialogue(fixed_id, res);
    g_in_hook = 0;
    return out;
}

static const char* Detour_GetTextCStr(void* lang_mgr, const char* id, const char* fallback) {
    const char* res = g_orig_gettext_cstr(lang_mgr, id, fallback);
    res = kobold_people_name(res);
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

static uint8_t* mapped_text(uintptr_t base, size_t* out_size) {
    const IMAGE_DOS_HEADER* dos = (const IMAGE_DOS_HEADER*)base;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return NULL;
    const IMAGE_NT_HEADERS64* nt = (const IMAGE_NT_HEADERS64*)(base + (uintptr_t)dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE || nt->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR64_MAGIC) {
        return NULL;
    }
    const IMAGE_SECTION_HEADER* section = IMAGE_FIRST_SECTION(nt);
    for (WORD i = 0; i < nt->FileHeader.NumberOfSections; ++i) {
        if (memcmp(section[i].Name, ".text", 5) == 0) {
            *out_size = section[i].Misc.VirtualSize;
            return (uint8_t*)(base + section[i].VirtualAddress);
        }
    }
    return NULL;
}

/* mask byte 1 must match. mask byte 0 is the RIP displacement and is skipped. */
static uint8_t* find_one(
    uint8_t* start,
    size_t size,
    const uint8_t* pattern,
    const uint8_t* mask,
    size_t length,
    int* out_count
) {
    uint8_t* found = NULL;
    int count = 0;
    uint8_t* cursor = start;
    uint8_t* end = start + size;
    while (cursor < end) {
        MEMORY_BASIC_INFORMATION info;
        if (!VirtualQuery(cursor, &info, sizeof(info))) break;
        uint8_t* region_end = (uint8_t*)info.BaseAddress + info.RegionSize;
        if (region_end <= cursor) break;
        uint8_t* scan_end = region_end < end ? region_end : end;
        DWORD protect = info.Protect & 0xFF;
        int executable = protect == PAGE_EXECUTE || protect == PAGE_EXECUTE_READ ||
            protect == PAGE_EXECUTE_READWRITE || protect == PAGE_EXECUTE_WRITECOPY;
        if (info.State == MEM_COMMIT && executable && (info.Protect & PAGE_GUARD) == 0 &&
            scan_end > cursor && (size_t)(scan_end - cursor) >= length) {
            size_t span = (size_t)(scan_end - cursor);
            for (size_t i = 0; i + length <= span; ++i) {
                size_t j = 0;
                for (; j < length; ++j) {
                    if (mask[j] && cursor[i + j] != pattern[j]) break;
                }
                if (j == length) {
                    count += 1;
                    if (count == 1) found = cursor + i;
                }
            }
        }
        cursor = scan_end;
    }
    *out_count = count;
    return count == 1 ? found : NULL;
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

static int patch_race_draw(uint8_t* site);
static int patch_lifeform(uint8_t* site);
static void patch_mod_warning(uint8_t* text, size_t text_size, uintptr_t base);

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

    /* Prologues are zero RIP-relative, so the stolen bytes can be copied as-is. */
    const uint8_t sig_gt[10] = {0x48, 0x89, 0x74, 0x24, 0x10, 0x57, 0x48, 0x83, 0xEC, 0x20};
    const uint8_t sig_gtc[15] = {
        0x48, 0x89, 0x6C, 0x24, 0x10, 0x48, 0x89, 0x74, 0x24, 0x18, 0x57, 0x48, 0x83, 0xEC, 0x40
    };
    const uint8_t pat_gt[] = {
        0x48, 0x89, 0x74, 0x24, 0x10, 0x57, 0x48, 0x83, 0xEC, 0x20,
        0x48, 0x8B, 0x05, 0x00, 0x00, 0x00, 0x00,
        0x48, 0x8B, 0xFA, 0x48, 0x8B, 0xF1, 0x48, 0x39, 0x42, 0x18
    };
    const uint8_t msk_gt[] = {
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 0, 0, 0, 0,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1
    };
    const uint8_t pat_gtc[] = {
        0x48, 0x89, 0x6C, 0x24, 0x10, 0x48, 0x89, 0x74, 0x24, 0x18, 0x57, 0x48, 0x83, 0xEC, 0x40,
        0x0F, 0x57, 0xC0, 0x49, 0x8B, 0xE8, 0x48, 0x8B, 0xF2, 0x48, 0x8B, 0xF9
    };
    const uint8_t msk_gtc[] = {
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
    };
    _Static_assert(sizeof(pat_gt) == sizeof(msk_gt), "GetText pattern mask");
    _Static_assert(sizeof(pat_gtc) == sizeof(msk_gtc), "GetTextCStr pattern mask");

    size_t text_size = 0;
    uint8_t* text = mapped_text(base, &text_size);
    int gt_count = 0;
    int gtc_count = 0;
    uint8_t* gt = text ? find_one(text, text_size, pat_gt, msk_gt, sizeof(pat_gt), &gt_count) : NULL;
    uint8_t* gtc = text ? find_one(text, text_size, pat_gtc, msk_gtc, sizeof(pat_gtc), &gtc_count) : NULL;
    if (!text) {
        log_msg("[NullHorizon] No mapped .text section. Text hook skipped.");
    }
    if (!gt) {
        log_msg("[NullHorizon] GetText pattern matched %d times. Hook skipped.", gt_count);
    }
    if (!gtc) {
        log_msg("[NullHorizon] GetTextCStr pattern matched %d times. Hook skipped.", gtc_count);
    }
    int ok1 = 0;
    int ok2 = 0;
    if (gt) {
        log_msg("[NullHorizon] GetText RVA 0x%llx", (unsigned long long)((uintptr_t)gt - base));
        ok1 = install_hook((uintptr_t)gt, sig_gt, sizeof(sig_gt), (uintptr_t)Detour_GetText, (void**)&g_orig_gettext);
    }
    if (gtc) {
        log_msg("[NullHorizon] GetTextCStr RVA 0x%llx", (unsigned long long)((uintptr_t)gtc - base));
        ok2 = install_hook((uintptr_t)gtc, sig_gtc, sizeof(sig_gtc), (uintptr_t)Detour_GetTextCStr, (void**)&g_orig_gettext_cstr);
    }
    log_msg("[NullHorizon] Hooks installed: GetText=%d GetTextCStr=%d", ok1, ok2);

    /* Inhabited systems draw a people with (seed * 3) >> 32, so the result is
       0, 1, or 2. The same slot is later set to 7 for an uncharted system.
       Widen the draw to four and store 0, 1, 2, or 3 the same way. A pattern
       that is not unique is left alone. */
    const uint8_t pat_race[] = {
        0x4B, 0x8D, 0x04, 0x40, 0x48, 0xC1, 0xE8, 0x20, 0x89, 0x45, 0x0C
    };
    const uint8_t msk_race[] = {1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1};
    int race_count = 0;
    uint8_t* race = text ? find_one(text, text_size, pat_race, msk_race, sizeof(pat_race), &race_count) : NULL;
    if (!race) {
        log_msg("[NullHorizon] Race draw matched %d times. Patch skipped.", race_count);
    } else {
        log_msg("[NullHorizon] Race draw RVA 0x%llx", (unsigned long long)((uintptr_t)race - base));
        log_msg("[NullHorizon] Race draw patched: %d", patch_race_draw(race));
    }

    /* Only 0, 1, and 2 take the lifeform branch. 3 fell through with the
       non-peoples. Give 3 that same branch and mark the next race name. */
    const uint8_t pat_life[] = {
        0x83, 0xFB, 0x02,
        0x75, 0x12,
        0xC7, 0x85, 0xE0, 0x01, 0x00, 0x00, 0x05, 0x00, 0x00, 0x00,
        0x41, 0xBF, 0x01, 0x00, 0x00, 0x00,
        0xEB, 0x16,
        0x41, 0xBF, 0x06, 0x00, 0x00, 0x00,
        0xC7, 0x85, 0xE0, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
        0x0F, 0x8F
    };
    const uint8_t msk_life[] = {
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1
    };
    _Static_assert(sizeof(pat_life) == sizeof(msk_life), "lifeform pattern mask");
    int life_count = 0;
    uint8_t* life = text ? find_one(text, text_size, pat_life, msk_life, sizeof(pat_life), &life_count) : NULL;
    if (!life) {
        log_msg("[NullHorizon] Lifeform switch matched %d times. Patch skipped.", life_count);
    } else {
        log_msg("[NullHorizon] Lifeform switch RVA 0x%llx", (unsigned long long)((uintptr_t)life - base));
        log_msg("[NullHorizon] Lifeform switch patched: %d", patch_lifeform(life));
    }
    patch_mod_warning(text, text_size, base);
    return 0;
}

/* Phase 0xC is the "you appear to be running a modded version" screen.
   The previous phase writes 0xC as the next phase. 0xD is the phase that
   screen advances to after the button. On build 27085133 this mov is unique.
   A missing or repeated pattern is left alone. */
static void patch_mod_warning(uint8_t* text, size_t text_size, uintptr_t base) {
    const uint8_t pat[] = {
        0xBE, 0x0C, 0x00, 0x00, 0x00,
        0x89, 0xB7, 0xC4, 0x0A, 0x00, 0x00
    };
    const uint8_t msk[] = {1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1};
    int count = 0;
    uint8_t* site = text ? find_one(text, text_size, pat, msk, sizeof(pat), &count) : NULL;
    if (!site) {
        log_msg("[NullHorizon] Mod warning advance matched %d times. Patch skipped.", count);
        return;
    }
    DWORD old_prot = 0;
    if (!VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &old_prot)) {
        log_msg("[NullHorizon] Mod warning VirtualProtect failed.");
        return;
    }
    site[1] = 0x0D;
    VirtualProtect(site, 5, old_prot, &old_prot);
    FlushInstructionCache(GetCurrentProcess(), site, 5);
    log_msg("[NullHorizon] Mod warning skipped. RVA 0x%llx",
            (unsigned long long)((uintptr_t)site - base));
}

/* Replace lea rax,[r8+r8*2]; shr rax,32; mov [rbp+0Ch],eax with a four-way draw. */
static int patch_race_draw(uint8_t* site) {
    const uint8_t expect[] = {
        0x4B, 0x8D, 0x04, 0x40,
        0x48, 0xC1, 0xE8, 0x20,
        0x89, 0x45, 0x0C
    };
    if (memcmp(site, expect, sizeof(expect)) != 0) return 0;
    uint8_t* page = alloc_near_page((uintptr_t)site);
    if (!page) {
        log_msg("[NullHorizon] Race draw cave allocation failed.");
        return 0;
    }
    uint8_t cave[] = {
        0x49, 0x6B, 0xC0, 0x04,
        0x48, 0xC1, 0xE8, 0x20,
        0x89, 0x45, 0x0C,
        0xE9, 0x00, 0x00, 0x00, 0x00
    };
    const size_t jmp_at = sizeof(cave) - 5;
    uintptr_t next = (uintptr_t)site + sizeof(expect);
    intptr_t back = (intptr_t)next - (intptr_t)((uintptr_t)page + jmp_at + 5);
    intptr_t into = (intptr_t)(uintptr_t)page - (intptr_t)((uintptr_t)site + 5);
    if (back < INT32_MIN || back > INT32_MAX || into < INT32_MIN || into > INT32_MAX) {
        log_msg("[NullHorizon] Race draw jump does not fit.");
        return 0;
    }
    memcpy(page, cave, sizeof(cave));
    *(int32_t*)(page + jmp_at + 1) = (int32_t)back;

    DWORD old_prot = 0;
    if (!VirtualProtect(site, sizeof(expect), PAGE_EXECUTE_READWRITE, &old_prot)) {
        log_msg("[NullHorizon] Race draw protect failed.");
        return 0;
    }
    site[0] = 0xE9;
    *(int32_t*)(site + 1) = (int32_t)into;
    for (size_t i = 5; i < sizeof(expect); ++i) site[i] = 0x90;
    VirtualProtect(site, sizeof(expect), old_prot, &old_prot);
    FlushInstructionCache(GetCurrentProcess(), site, sizeof(expect));
    return 1;
}

/* cmp ebx,2 / jne other  becomes a branch that also accepts 3. */
static int patch_lifeform(uint8_t* site) {
    const uint8_t head[] = {0x83, 0xFB, 0x02, 0x75, 0x12};
    if (memcmp(site, head, sizeof(head)) != 0) return 0;
    uint8_t* page = alloc_near_page((uintptr_t)site);
    if (!page) {
        log_msg("[NullHorizon] Lifeform cave allocation failed.");
        return 0;
    }
    const uintptr_t race2 = (uintptr_t)site + 5;
    const uintptr_t other = (uintptr_t)site + 23;
    const uintptr_t next = (uintptr_t)site + 45;
    uint8_t cave[80];
    size_t n = 0;
    cave[n++] = 0x83; cave[n++] = 0xFB; cave[n++] = 0x02;
    cave[n++] = 0x0F; cave[n++] = 0x84; size_t je_at = n; n += 4;
    cave[n++] = 0x83; cave[n++] = 0xFB; cave[n++] = 0x03;
    cave[n++] = 0x0F; cave[n++] = 0x85; size_t jne_at = n; n += 4;
    const uint8_t body[] = {
        0xC7, 0x85, 0xE0, 0x01, 0x00, 0x00, 0x03, 0x00, 0x00, 0x00,
        0x45, 0x33, 0xFF,
        0xBB, 0x00, 0x00, 0x00, 0x00,
        0x48, 0xB8
    };
    memcpy(cave + n, body, sizeof(body));
    n += sizeof(body);
    *(uint64_t*)(cave + n) = (uint64_t)(uintptr_t)&g_name_kobold;
    n += 8;
    cave[n++] = 0xC6; cave[n++] = 0x00; cave[n++] = 0x01;
    size_t jmp_at = n;
    cave[n++] = 0xE9; n += 4;
    intptr_t to_race2 = (intptr_t)race2 - (intptr_t)((uintptr_t)page + je_at + 4);
    intptr_t to_other = (intptr_t)other - (intptr_t)((uintptr_t)page + jne_at + 4);
    intptr_t to_next = (intptr_t)next - (intptr_t)((uintptr_t)page + jmp_at + 5);
    intptr_t into = (intptr_t)(uintptr_t)page - (intptr_t)((uintptr_t)site + 5);
    if (to_race2 < INT32_MIN || to_race2 > INT32_MAX
        || to_other < INT32_MIN || to_other > INT32_MAX
        || to_next < INT32_MIN || to_next > INT32_MAX
        || into < INT32_MIN || into > INT32_MAX) {
        log_msg("[NullHorizon] Lifeform jump does not fit.");
        return 0;
    }
    *(int32_t*)(cave + je_at) = (int32_t)to_race2;
    *(int32_t*)(cave + jne_at) = (int32_t)to_other;
    *(int32_t*)(cave + jmp_at + 1) = (int32_t)to_next;
    memcpy(page, cave, n);

    DWORD old_prot = 0;
    if (!VirtualProtect(site, sizeof(head), PAGE_EXECUTE_READWRITE, &old_prot)) {
        log_msg("[NullHorizon] Lifeform protect failed.");
        return 0;
    }
    site[0] = 0xE9;
    *(int32_t*)(site + 1) = (int32_t)into;
    VirtualProtect(site, sizeof(head), old_prot, &old_prot);
    FlushInstructionCache(GetCurrentProcess(), site, sizeof(head));
    FlushInstructionCache(GetCurrentProcess(), page, n);
    return 1;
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
