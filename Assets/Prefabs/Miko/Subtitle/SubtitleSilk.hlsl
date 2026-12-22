// 巻物の紙と、巻いた端で共に使う色です。上下の縁の朱の布と金の線を描きます。
#ifndef MOUTHOFGOD_SUBTITLE_SILK
#define MOUTHOFGOD_SUBTITLE_SILK

// fromEdge は、紙の上か下の端からの距離（m）です。pixel は 1 画素の大きさ（m）です。
half3 SilkBorder(half3 paper, half3 silk, half3 gold, float fromEdge, float silkWidth, float goldWidth, float pixel)
{
    half3 color = lerp(gold, paper, smoothstep(-pixel, pixel, fromEdge - silkWidth - goldWidth));
    return lerp(silk, color, smoothstep(-pixel, pixel, fromEdge - silkWidth));
}
#endif
