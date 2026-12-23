using System;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace MouthOfGod.Core.Editor
{
    /// <summary>
    /// 最後の Play で使ったシェーダーを、<c>ShaderWarmUp</c> が読む一覧に足します。
    /// </summary>
    /// <remarks>
    /// <para>
    /// 前の記録は消しません。画面だけで動かした記録と、ヘッドセットをつないだ記録を、1 つの一覧に集めるためです。
    /// </para>
    /// <para>
    /// Unity は、描いたことのあるシェーダーの組み合わせを数えています。
    /// 数えた物を保存する機能は公開されていないので、リフレクションで呼びます。
    /// Unity を上げて見つからなくなったら、例外で知らせます。
    /// </para>
    /// </remarks>
    public static class ShaderWarmUpRecorder
    {
        private const string ListPath = "Assets/Resources/ShaderWarmUpList.shadervariants";
        private const string TemporaryPath = "Assets/ShaderWarmUpTemporary.shadervariants";

        /// <summary>数えた記録を空にします。記録する Play の前に呼びます。</summary>
        [MenuItem("MouthOfGod/Shader Warm Up/1 記録を空にする")]
        public static void ClearRecord()
        {
            CallShaderUtil("ClearCurrentShaderVariantCollection");
        }

        /// <summary>数えた記録を、一覧に足して保存します。</summary>
        [MenuItem("MouthOfGod/Shader Warm Up/2 一覧に足す")]
        public static void AddRecordToList()
        {
            CallShaderUtil("SaveCurrentShaderVariantCollection", TemporaryPath);
            var recorded = AssetDatabase.LoadAssetAtPath<ShaderVariantCollection>(TemporaryPath);
            var list = AssetDatabase.LoadAssetAtPath<ShaderVariantCollection>(ListPath);
            if (list == null)
            {
                list = new ShaderVariantCollection();
                AssetDatabase.CreateAsset(list, ListPath);
            }

            int countBefore = list.variantCount;
            AddVariants(recorded, list);
            EditorUtility.SetDirty(list);
            AssetDatabase.SaveAssetIfDirty(list);
            AssetDatabase.DeleteAsset(TemporaryPath);
            Debug.Log($"[ShaderWarmUpRecorder] {list.variantCount - countBefore} 個を足しました。一覧は {list.variantCount} 個です。");
        }

        private static void AddVariants(ShaderVariantCollection recorded, ShaderVariantCollection list)
        {
            SerializedProperty shaders = new SerializedObject(recorded).FindProperty("m_Shaders");
            for (int i = 0; i < shaders.arraySize; i++)
            {
                SerializedProperty entry = shaders.GetArrayElementAtIndex(i);
                var shader = entry.FindPropertyRelative("first").objectReferenceValue as Shader;
                if (shader == null)
                {
                    continue;
                }

                SerializedProperty variants = entry.FindPropertyRelative("second.variants");
                for (int j = 0; j < variants.arraySize; j++)
                {
                    SerializedProperty variant = variants.GetArrayElementAtIndex(j);
                    string keywords = variant.FindPropertyRelative("keywords").stringValue;
                    list.Add(new ShaderVariantCollection.ShaderVariant
                    {
                        shader = shader,
                        passType = (PassType)variant.FindPropertyRelative("passType").intValue,
                        keywords = keywords.Split(' ', StringSplitOptions.RemoveEmptyEntries),
                    });
                }
            }
        }

        private static void CallShaderUtil(string methodName, params object[] arguments)
        {
            MethodInfo method = typeof(ShaderUtil).GetMethod(
                methodName,
                BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
            if (method == null)
            {
                throw new MissingMethodException(nameof(ShaderUtil), methodName);
            }

            method.Invoke(null, arguments);
        }
    }
}
