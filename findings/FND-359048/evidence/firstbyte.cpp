// For every byte b: can a P2WSH witness script whose first byte is b be spent validly?
// Runs VerifyScript of the pinned node (bitcoin-dev d8b78453, src/script/interpreter.cpp)
// on OP_0 <sha256(script)> with consensus flags, over a bounded family of scripts and
// witness stacks, with a signature checker that accepts every signature and lock time.
#include <script/interpreter.h>
#include <script/script.h>
#include <script/script_error.h>
#include <crypto/sha256.h>
#include <cstdio>
#include <map>
#include <string>
#include <vector>
typedef std::vector<unsigned char> V;
struct Stub : BaseSignatureChecker {
    bool CheckECDSASignature(const V&, const V&, const CScript&, SigVersion) const override { return true; }
    bool CheckLockTime(const CScriptNum&) const override { return true; }
    bool CheckSequence(const CScriptNum&) const override { return true; }
};
static std::vector<V> suffixes, heads_extra;
static std::vector<std::vector<V>> stacks;
static void gen_suffix(V cur, int depth) {
    suffixes.push_back(cur);
    if (depth == 3) return;
    static const unsigned char alpha[] = {0x51, 0x00, 0x75, 0x6d, 0x68, 0x87, 0x91, 0x69};
    for (unsigned char a : alpha) { V n = cur; n.push_back(a); gen_suffix(n, depth + 1); }
}
static void gen_stack(std::vector<V> cur, int depth, const std::vector<V>& el) {
    stacks.push_back(cur);
    if (depth == 4) return;
    for (const V& e : el) { auto n = cur; n.push_back(e); gen_stack(n, depth + 1, el); }
}
int main() {
    Stub checker;
    const script_verify_flags flags = SCRIPT_VERIFY_P2SH | SCRIPT_VERIFY_WITNESS | SCRIPT_VERIFY_DERSIG |
        SCRIPT_VERIFY_CHECKLOCKTIMEVERIFY | SCRIPT_VERIFY_CHECKSEQUENCEVERIFY | SCRIPT_VERIFY_NULLDUMMY;
    V pk(33, 0x02), sig = {0x30, 0x06, 0x02, 0x01, 0x01, 0x02, 0x01, 0x01, 0x01};
    std::vector<V> el = {V{}, V{1}, V{2}, pk, sig};
    gen_suffix(V{}, 0);
    gen_stack({}, 0, el);
    stacks.push_back(std::vector<V>(5, V{1}));
    stacks.push_back(std::vector<V>(6, V{1}));
    unsigned long long total = 0;
    int n_valid = 0, n_invalid = 0;
    std::string invalid_list;
    for (int b = 0; b < 256; ++b) {
        std::vector<V> heads;
        heads.push_back(V{(unsigned char)b});
        if (b >= 1 && b <= 0x4b) { V h{(unsigned char)b}; h.insert(h.end(), b, 0x01); heads.push_back(h); }
        if (b == 0x4c) heads.push_back(V{0x4c, 0x01, 0x01});
        if (b == 0x4d) heads.push_back(V{0x4d, 0x01, 0x00, 0x01});
        if (b == 0x4e) heads.push_back(V{0x4e, 0x01, 0x00, 0x00, 0x00, 0x01});
        bool found = false; unsigned long long tried = 0;
        std::map<std::string, unsigned long long> errs;
        V okscript; std::vector<V> okstack;
        for (size_t hi = heads.size(); hi-- > 0 && !found;) {
            for (const V& suf : suffixes) {
                V s = heads[hi]; s.insert(s.end(), suf.begin(), suf.end());
                unsigned char h[32]; CSHA256().Write(s.data(), s.size()).Finalize(h);
                CScript spk; spk << OP_0 << V(h, h + 32);
                for (const auto& st : stacks) {
                    CScriptWitness w; w.stack = st; w.stack.push_back(s);
                    ScriptError err = SCRIPT_ERR_UNKNOWN_ERROR;
                    ++tried;
                    if (VerifyScript(CScript(), spk, &w, flags, checker, &err)) { found = true; okscript = s; okstack = st; break; }
                    errs[ScriptErrorString(err)]++;
                }
                if (found) break;
            }
        }
        total += tried;
        if (found) {
            ++n_valid;
            printf("0x%02x VALID   after %llu tries: script ", b, tried);
            for (unsigned char c : okscript) printf("%02x", c);
            printf(" stack [");
            for (size_t i = 0; i < okstack.size(); ++i) { if (i) printf(","); if (okstack[i].empty()) printf("-"); for (unsigned char c : okstack[i]) printf("%02x", c); }
            printf("]\n");
        } else {
            ++n_invalid;
            char buf[8]; snprintf(buf, sizeof buf, "%02x ", b); invalid_list += buf;
            printf("0x%02x INVALID in all %llu tries:", b, tried);
            for (auto& kv : errs) printf(" [%s x%llu]", kv.first.c_str(), kv.second);
            printf("\n");
        }
        fflush(stdout);
    }
    printf("INVALID_FIRST_BYTES: %s\n", invalid_list.c_str());
    printf("RESULT: valid=%d invalid=%d total_verifyscript_calls=%llu suffixes=%zu stacks=%zu\n", n_valid, n_invalid, total, suffixes.size(), stacks.size());
    return 0;
}
