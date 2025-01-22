dir1 = File.directory();
//setBatchMode("hide");
run("Bio-Formats Macro Extensions");
run("Set Measurements...", "mean stack display redirect=None decimal=3");

list = getFileList(dir1);
for (i=0; i<list.length; i++) {
    if (endsWith(list[i], ".nd2")){ 
    Ext.openImagePlus(dir1+list[i]);
    analyzeFRAP();
        }}
        
function analyzeFRAP(){
		image=getTitle();
		originalname=getTitle();
		run("Image Stabilizer", "transformation=Translation maximum_pyramid_levels=4 template_update_coefficient=0.99 maximum_iterations=1000 error_tolerance=0.000000001");
		wait(4000);
		makeRectangle(20, 20, 561, 861);
		run("Crop");
		title = replace(originalname, ".nd2", "");
		newTitle = "Drift_" + title+".tif";
		rename(newTitle);
		save(dir1+"/"+newTitle);
		wait(2000);
		image=getTitle();
		setSlice(1);
		run("Duplicate...", " ");
		rename("img1");
		selectWindow(image);
		setSlice(2);
		run("Duplicate...", " ");
		rename("img2");
		imageCalculator("Divide create 32-bit", "img1","img2");
		close("img1");
		run("Gaussian Blur...", "sigma=1");
		run("8-bit");
		run("Smooth");
		run("Auto Threshold", "method=MaxEntropy white");
		run("Convert to Mask");
		run("Fill Holes");
		run("Erode");
		run("Erode");
		run("Analyze Particles...", "size=50-2000 pixel show=[Overlay Masks] exclude add");
		saveAs("Tiff", dir1+"/Mask-FRAP_"+image);
		dropletmask=getTitle();
		
		selectImage("img2");
		setAutoThreshold("Default dark");
		run("Convert to Mask");
		backgroundmask=getTitle();
		
		imageCalculator("Subtract", backgroundmask, dropletmask);
		setOption("BlackBackground", true);
		//setAutoThreshold("Default dark");
		run("Create Selection");
		
		roiManager("add");
		run("Select None");
		selectImage(backgroundmask);
		run("Invert");
		run("Create Selection");
		roiManager("add");
		roiManager("remove slice info");
		saveAs("Tiff", dir1+"/Mask-BG_"+image);
		selectImage(image);
		close("\\Others");
		roiManager("multi-measure measure_all one append");
		newimage=replace(image, ".tif", "");
		saveAs("Results", dir1+"/"+newimage+"_results.csv");
		close("*");
		run("Clear Results");
		roiManager("delete");
}