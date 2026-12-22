using System;

namespace MouthOfGod.Miko
{
    /// <summary>字幕の文を、読みやすい所で行に分けます。</summary>
    /// <remarks>
    /// 幅だけで自動で折り返すと、「the」で行が終わったり、2 行目が 1 語だけになったりします。
    /// 文の切れ目を優先し、次に行の長さをそろえます。
    /// </remarks>
    public static class SubtitleLineBreaker
    {
        private const int OverflowCost = 1000;
        private const int SentenceEndBonus = 24;
        private const int CommaBonus = 12;
        private const int DanglingWordCost = 14;

        // 次の語と離すと読みにくい語です。行の終わりに置かないようにします。
        private static readonly string[] _leadingWords =
        {
            "a", "an", "and", "at", "but", "by", "for", "from", "in", "of", "on", "or", "our", "the", "to", "with", "your",
        };

        /// <summary>
        /// 1 行が <paramref name="maxCharacters"/> 字以内になる、いちばん少ない行数に分けます。
        /// </summary>
        /// <param name="text">1 行の文です。<see langword="null"/> なら空の文を返します。改行が入っていれば、そのまま返します。</param>
        /// <param name="maxCharacters">1 行の文字数の上限です。</param>
        /// <returns>改行を入れた文です。上限より長い 1 語は、分けずに残します。</returns>
        public static string BreakIntoLines(string text, int maxCharacters)
        {
            if (string.IsNullOrEmpty(text) || text.Contains("\n") || text.Length <= maxCharacters) return text ?? "";
            for (int lineCount = 2; ; lineCount++)
            {
                (int cost, string lines) = FindBestBreaks(text, lineCount, maxCharacters, (float)text.Length / lineCount);
                if (cost < OverflowCost || lineCount >= text.Split(' ').Length) return lines;
            }
        }

        private static (int cost, string lines) FindBestBreaks(string text, int lineCount, int maxCharacters, float idealLength)
        {
            int wholeCost = LengthCost(text, maxCharacters, idealLength);
            if (lineCount == 1) return (wholeCost, text);
            (int cost, string lines) best = (int.MaxValue, text);
            for (int space = text.IndexOf(' '); space > 0; space = text.IndexOf(' ', space + 1))
            {
                string head = text.Substring(0, space);
                (int restCost, string rest) = FindBestBreaks(text.Substring(space + 1), lineCount - 1, maxCharacters, idealLength);
                if (restCost == int.MaxValue) continue;
                int cost = LengthCost(head, maxCharacters, idealLength) + EndingCost(head) + restCost;
                if (cost < best.cost) best = (cost, head + "\n" + rest);
            }
            return best;
        }

        private static int LengthCost(string line, int maxCharacters, float idealLength)
            => (line.Length > maxCharacters ? OverflowCost : 0) + (int)Math.Abs(line.Length - idealLength);

        private static int EndingCost(string line)
        {
            char last = line[line.Length - 1];
            if (last == '.' || last == '!' || last == '?') return -SentenceEndBonus;
            if (last == ',') return -CommaBonus;
            string word = line.Substring(line.LastIndexOf(' ') + 1).ToLowerInvariant();
            return Array.IndexOf(_leadingWords, word) >= 0 ? DanglingWordCost : 0;
        }
    }
}
