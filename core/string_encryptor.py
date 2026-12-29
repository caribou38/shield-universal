#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Obfuscation XOR de littéraux. Ce mécanisme n'est pas un coffre à secrets."""

import base64
import secrets
from typing import Dict, List


def _xor(data: bytes, key: bytes) -> bytes:
    return bytes(value ^ key[index % len(key)] for index, value in enumerate(data))


def encrypt_strings_for(lang: str, strings: List[str]) -> Dict:
    key = secrets.token_bytes(32)
    encrypted = {value: base64.b64encode(_xor(value.encode("utf-8"), key)).decode("ascii") for value in strings}
    key_bytes = ", ".join(str(value) for value in key)
    signed_key_bytes = ", ".join(str(value if value < 128 else value - 256) for value in key)
    key_hex = key.hex()
    snippets = {
        "js": f'''const shieldKey = Uint8Array.from(atob("{base64.b64encode(key).decode()}"), c => c.charCodeAt(0));
export function shieldDec(value) {{
  const data = Uint8Array.from(atob(value), c => c.charCodeAt(0));
  const plain = data.map((b, i) => b ^ shieldKey[i % shieldKey.length]);
  return new TextDecoder().decode(plain);
}}
''',
        "ts": f'''const shieldKey = Uint8Array.from(atob("{base64.b64encode(key).decode()}"), c => c.charCodeAt(0));
export function shieldDec(value: string): string {{
  const data = Uint8Array.from(atob(value), c => c.charCodeAt(0));
  const plain = data.map((b, i) => b ^ shieldKey[i % shieldKey.length]);
  return new TextDecoder().decode(plain);
}}
''',
        "python": f'''import base64
_SHIELD_KEY = bytes.fromhex("{key_hex}")
def shield_dec(value: str) -> str:
    data = base64.b64decode(value)
    return bytes(b ^ _SHIELD_KEY[i % len(_SHIELD_KEY)] for i, b in enumerate(data)).decode("utf-8")
''',
        "java": f'''import java.util.Base64;
import java.nio.charset.StandardCharsets;
public final class Shield {{
    private static final byte[] KEY = {{{signed_key_bytes}}};
    private Shield() {{}}
    public static String dec(String value) {{
        byte[] data = Base64.getDecoder().decode(value);
        byte[] plain = new byte[data.length];
        for (int i = 0; i < data.length; i++) plain[i] = (byte)(data[i] ^ KEY[i % KEY.length]);
        return new String(plain, StandardCharsets.UTF_8);
    }}
}}
''',
        "kotlin": f'''import java.util.Base64
object Shield {{
    private val KEY = byteArrayOf({", ".join(str(v if v < 128 else v - 256) for v in key)})
    @JvmStatic fun dec(value: String): String {{
        val data = Base64.getDecoder().decode(value)
        val plain = ByteArray(data.size) {{ i -> (data[i].toInt() xor KEY[i % KEY.size].toInt()).toByte() }}
        return String(plain, Charsets.UTF_8)
    }}
}}
''',
        "swift": f'''import Foundation
enum Shield {{
    private static let key: [UInt8] = [{key_bytes}]
    static func dec(_ value: String) -> String {{
        guard let data = Data(base64Encoded: value) else {{ return "" }}
        let plain = data.enumerated().map {{ $0.element ^ key[$0.offset % key.count] }}
        return String(bytes: plain, encoding: .utf8) ?? ""
    }}
}}
''',
        "csharp": f'''using System;
using System.Text;
internal static class Shield {{
    private static readonly byte[] Key = {{{key_bytes}}};
    internal static string Dec(string value) {{
        var data = Convert.FromBase64String(value);
        var plain = new byte[data.Length];
        for (var i = 0; i < data.Length; i++) plain[i] = (byte)(data[i] ^ Key[i % Key.Length]);
        return Encoding.UTF8.GetString(plain);
    }}
}}
''',
        "cpp": f'''#pragma once
#include <cstdint>
#include <string>
namespace shield {{
static const std::uint8_t key[] = {{{key_bytes}}};
inline std::string decodeBase64(const std::string& input) {{
    static const std::string alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    std::string output; int accumulator = 0, bits = -8;
    for (unsigned char c : input) {{
        if (c == '=') break;
        auto position = alphabet.find(c);
        if (position == std::string::npos) continue;
        accumulator = (accumulator << 6) + static_cast<int>(position); bits += 6;
        if (bits >= 0) {{ output.push_back(char((accumulator >> bits) & 0xFF)); bits -= 8; }}
    }}
    return output;
}}
inline std::string dec(const std::string& value) {{
    std::string data = decodeBase64(value), plain = data;
    for (size_t i = 0; i < data.size(); ++i) plain[i] = char(std::uint8_t(data[i]) ^ key[i % sizeof(key)]);
    return plain;
}}
}}
''',
        "go": f'''package shield
import "encoding/base64"
var key = []byte{{{key_bytes}}}
func Dec(value string) string {{
    data, err := base64.StdEncoding.DecodeString(value); if err != nil {{ return "" }}
    plain := make([]byte, len(data))
    for i := range data {{ plain[i] = data[i] ^ key[i%len(key)] }}
    return string(plain)
}}
''',
        "rust": f'''// Nécessite la crate base64 = "0.22".
use base64::{{engine::general_purpose, Engine as _}};
static KEY: &[u8] = &[{key_bytes}];
pub fn dec(value: &str) -> String {{
    let data = general_purpose::STANDARD.decode(value).unwrap_or_default();
    let plain: Vec<u8> = data.iter().enumerate().map(|(i, b)| *b ^ KEY[i % KEY.len()]).collect();
    String::from_utf8_lossy(&plain).into_owned()
}}
''',
    }
    if lang not in snippets:
        raise ValueError(f"Langage non pris en charge : {lang}")
    return {"key_hex": key_hex, "encrypted": encrypted, "language": lang, "snippet": snippets[lang],
            "usage": "Obfuscation seulement : la clé accompagne nécessairement le client."}
