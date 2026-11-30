#include "License.h"
#include <juce_cryptography/juce_cryptography.h>
extern "C" {
#include "../../ThirdParty/ed25519/ed25519.h"
}

namespace wr
{
namespace
{
// chave pública de produção (a privada fica só com o Heitor)
const char* kPublicHex = "76b043e32590e2d8a928d1d4bc6153d6f7c1c19cfcd5e466cdc7339365b8841c";
const char* kDomain = "WMusicRack-licenca-v1";
const char* kB32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";

juce::MemoryBlock testKey;
int testPlatform = 0;            // 0 = real; 1 = Windows; 2 = Mac
juce::String testMachine;

bool fromBase32 (const juce::String& s, juce::MemoryBlock& out)
{
    out.reset();
    juce::uint32 buf = 0; int bits = 0;
    for (auto c : s)
    {
        const char* p = std::strchr (kB32, (char) c);
        if (p == nullptr || c == 0) return false;
        buf = (buf << 5) | (juce::uint32) (p - kB32); bits += 5;
        if (bits >= 8) { bits -= 8; const auto b = (juce::uint8) ((buf >> bits) & 0xff); out.append (&b, 1); }
    }
    return true;
}

juce::String toBase32 (const juce::uint8* d, size_t n)
{
    juce::String s; juce::uint32 buf = 0; int bits = 0;
    for (size_t i = 0; i < n; ++i)
    {
        buf = (buf << 8) | d[i]; bits += 8;
        while (bits >= 5) { bits -= 5; s << kB32[(buf >> bits) & 31]; }
    }
    if (bits > 0) s << kB32[(buf << (5 - bits)) & 31];
    return s;
}

void publicKey (unsigned char out[32])
{
    if (testKey.getSize() == 32) { std::memcpy (out, testKey.getData(), 32); return; }
    juce::MemoryBlock mb; mb.loadFromHexString (kPublicHex);
    std::memcpy (out, mb.getData(), 32);
}

bool isWindows() { if (testPlatform) return testPlatform == 1;
                   #if JUCE_WINDOWS
                    return true;
                   #else
                    return false;
                   #endif
                 }
bool isMac()     { if (testPlatform) return testPlatform == 2;
                   #if JUCE_MAC
                    return true;
                   #else
                    return false;
                   #endif
                 }
}

juce::String License::machineCode()
{
    if (testMachine.isNotEmpty()) return testMachine;
    auto id = juce::SystemStats::getUniqueDeviceID();
    if (id.isEmpty()) id = juce::SystemStats::getComputerName() + juce::SystemStats::getLogonName();
    const juce::SHA256 h (id.toUTF8());
    const auto raw = h.getRawData();
    const auto b = toBase32 ((const juce::uint8*) raw.getData(), 5);
    return b.substring (0, 4) + "-" + b.substring (4, 8);
}

LicenseInfo License::check (const juce::String& serialIn)
{
    LicenseInfo li;
    juce::String s;
    for (auto c : serialIn.toUpperCase()) if (juce::CharacterFunctions::isLetterOrDigit (c)) s << juce::String::charToString (c);
    if (! s.startsWith ("WMRK")) { li.error = "This is not a WMusic Rack license key."; return li; }
    juce::MemoryBlock blob;
    if (! fromBase32 (s.substring (4), blob) || blob.getSize() < 10 + 64) { li.error = "The key is incomplete. Copy the whole key."; return li; }
    const auto* d = (const juce::uint8*) blob.getData();
    const size_t payload = blob.getSize() - 64;

    juce::MemoryBlock msg (kDomain, std::strlen (kDomain));
    msg.append (d, payload);
    unsigned char pub[32]; publicKey (pub);
    if (! ed25519_verify (d + payload, (const unsigned char*) msg.getData(), msg.getSize(), pub))
    { li.error = "Invalid key (signature does not match)."; return li; }

    if (d[0] != 1) { li.error = "This key is for a newer version of WMusic Rack."; return li; }
    const int flags = d[1];
    li.windows = (flags & 1) != 0; li.mac = (flags & 2) != 0;
    li.number = (int) ((juce::uint32) d[2] | ((juce::uint32) d[3] << 8) | ((juce::uint32) d[4] << 16) | ((juce::uint32) d[5] << 24));
    const int day = d[6] | (d[7] << 8);
    li.issued = juce::Time (2026, 0, 1, 12, 0, 0, 0, false) + juce::RelativeTime::days (day);
    size_t pos = 9;
    const int nm = d[8];
    if (pos + (size_t) nm * 5 + 1 > payload) { li.error = "Damaged key."; return li; }
    for (int i = 0; i < nm; ++i)
    {
        const auto c = toBase32 (d + pos, 5); pos += 5;
        li.machines.add (c.substring (0, 4) + "-" + c.substring (4, 8));
    }
    const int ln = d[pos++];
    if (pos + (size_t) ln > payload) { li.error = "Damaged key."; return li; }
    li.name = juce::String::fromUTF8 ((const char*) d + pos, ln);

    const bool linuxDev = ! isWindows() && ! isMac();   // compilação de teste em Linux
    if (! linuxDev && ! ((isWindows() && li.windows) || (isMac() && li.mac)))
    { li.error = "This key is for " + li.platformText() + ". Ask for a key for this system."; return li; }
    if (! li.machines.isEmpty() && ! li.machines.contains (machineCode()))
    { li.error = "This key belongs to another computer (" + li.machines.joinIntoString (", ") + ")."; return li; }
    li.valid = true;
    return li;
}

void License::setPublicKeyForTests (const juce::MemoryBlock& key) { testKey = key; }
void License::setPlatformForTests (bool w, bool m, const juce::String& machine) { testPlatform = w ? 1 : (m ? 2 : 0); testMachine = machine; }
} // namespace wr
