// Get directory where the macro is saved
macroPath = File.directory();
list = getFileList(macroPath);

// Loop through files in the folder
for (i = 0; i < list.length; i++) {
    if (endsWith(list[i], ".nd2")) {
        open(macroPath + list[i]);
        name = replace(list[i], ".nd2", ""); // Remove .nd2 suffix

        // Split movie into two parts: frames 1-12 and 12-23
        run("Make Substack...", "frames=1-12");
        saveAs("Tiff", macroPath + name + "-1.tif");
        close();

        run("Make Substack...", "frames=12-23");
        saveAs("Tiff", macroPath + name + "-2.tif");
        close();

        // Close original stack
        run("Close All");
    }
}
