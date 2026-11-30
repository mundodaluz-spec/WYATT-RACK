// WMusic Rack — chave de licença (Ed25519). Formato igual ao de ferramentas/licenca_formato.py
#pragma once
#include <juce_core/juce_core.h>

namespace wr
{
struct LicenseInfo
{
    bool valid = false;
    juce::String name;          // comprador
    int number = 0;             // nº da licença
    bool windows = false, mac = false;
    juce::Time issued;
    juce::StringArray machines; // vazio = qualquer computador do sistema comprado
    juce::String error;         // em inglês, para a tela
    juce::String platformText() const { return windows && mac ? "Windows + Mac" : (windows ? "Windows" : (mac ? "Mac" : "-")); }
};

namespace License
{
    // Código deste computador (8 caracteres, ex. "AB12-CD34"), para licenças presas a um computador.
    juce::String machineCode();
    // Confere a assinatura, o sistema e (se houver) o computador.
    LicenseInfo check (const juce::String& serial);
    // Só para os testes: outra chave pública (32 bytes) no lugar da de produção.
    void setPublicKeyForTests (const juce::MemoryBlock& key);
    // Só para os testes: finge outro sistema/computador.
    void setPlatformForTests (bool isWindows, bool isMac, const juce::String& machine);
}
} // namespace wr
