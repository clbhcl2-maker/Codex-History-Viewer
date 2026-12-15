using System;
using System.Drawing;
using System.Drawing.Imaging;
class OverlayTest {
    [STAThread] static int Main(string[] args){
        using(var b=new ReviewButton()){
            b.Place(new Rectangle(20,40,850,600),1);
            var expected=b.Bounds;
            expected.Offset(170,80);
            b.Place(new Rectangle(190,120,850,600),1);
            if(!b.HasLayer || b.Bounds!=expected)return 2;
            b.Place(new Rectangle(190,120,850,600),1.5);
            if(!b.HasLayer || b.Width<=expected.Width)return 3;
            using(var bmp=ReviewButton.Render(2,false,false,false,false,false))
                bmp.Save(args[0],ImageFormat.Png);
            return 0;
        }
    }
}
