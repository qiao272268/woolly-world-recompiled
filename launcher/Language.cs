// SPDX-License-Identifier: MPL-2.0
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;

static class Strings {
    internal const int Chinese = 0, Japanese = 1, English = 2;
    static readonly List<KeyValuePair<string,string>> translations = new List<KeyValuePair<string,string>>();

    internal static void Load(int language) {
        translations.Clear();
        if (language == Chinese) return;
        string resource = language == Japanese ? "Japanese.txt" : "English.txt";
        using (var reader = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(resource))) {
            string line;
            while ((line = reader.ReadLine()) != null) {
                int split = line.IndexOf('|');
                if (split > 0) translations.Add(new KeyValuePair<string,string>(line.Substring(0,split),line.Substring(split+1)));
            }
        }
        translations.Sort((a,b) => b.Key.Length.CompareTo(a.Key.Length));
    }

    internal static string Text(string value) {
        if (translations.Count == 0 || String.IsNullOrEmpty(value)) return value;
        foreach (var item in translations) value = value.Replace(item.Key,item.Value);
        return value;
    }
}
