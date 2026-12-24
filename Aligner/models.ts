// The model files, pinned by checksum: HubertFA v0.0.7 (Apache-2.0) and its pronunciation dictionary.
let base = "";
export const setModelBase = (url: string) => {
  base = url;
};

const file = (name: string, approxBytes: number, sha256: string) => ({ url: `${base}/${name}`, approxBytes, sha256 });

export const resolveAlignmentAssets = async () => {
  const model = file("hubertfa_v007_fp32_webgpu.onnx", 415220582, "f030e51006b2f16a9ff1b2dd8e95c0f10fe6ba3f3fcb8123104ebaf951669b61");
  const dictionary = file("hubertfa_v007_cmudict.txt", 3402616, "8c9301c6981039e23fbfaa3c8e09e83b2eca2bd969f2acc475ec491cbaac3de6");
  return {
    id: "hubertfa-v007",
    model,
    dictionary,
    phones: null,
    japaneseDictionary: {}, // lines with kanji can't be placed without it
    approxBytes: model.approxBytes + dictionary.approxBytes,
    languages: ["en", "zh", "ja"],
  };
};
