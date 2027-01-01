"""Where each landmark of the two heads lies in the official art, and on Cubbyte 13. Read by hand from enlarged pictures. Fixed: never change these to suit a version.

ART: pixels in enlarged crops, see CROP. V13: (x, z) seen from the front, in the space of the rig. "tip" marks a corner of the mesh rather than a spot of paint.
Left and right are the character's own. The older cub's right side is the near one, the younger cub's left side.
"""
CROP = {"Older": ((130, 70), 3.0), "Younger": ((710, 300), 3.5)}
ART = {
    "Older": dict(
        eyeR_top=(800, 617), eyeR_out=(704, 735), eyeR_low=(722, 795), eyeR_in=(1020, 855), irisR=(905, 775),
        eyeL_top=(1400, 818), eyeL_in=(1290, 915), irisL=(1385, 900),
        nose=(1228, 1000), nose_low=(1212, 1080), lip=(1170, 1155), mouthR=(690, 955), mouthL=(1285, 1180), openL=(1185, 1195), mouth_low=(960, 1330),
        fang_tip=(775, 1232), fang_root=(830, 1090),
        cheekR_up=(42, 805), cheekR_low=(12, 945), cheekL_up=(1497, 1118), cheekL_low=(1462, 1195),
        earR=(378, 335), earL=(1455, 580), earR_top=(390, 48), earL_top=(1440, 318), chin=(960, 1408),
        bolt1_top=(822, 305), bolt1_low=(1185, 775), bolt2_top=(1032, 330), bolt2_low=(1303, 778),
        sign_ring=(250, 980), sign_end=(545, 870), hair1=(1145, 48), hair2=(1307, 155)),
    "Younger": dict(
        eyeL_top=(880, 553), eyeL_out=(980, 685), eyeL_low=(925, 793), eyeL_in=(665, 680), irisL=(802, 652),
        eyeR_top=(385, 478), eyeR_in=(407, 590), irisR=(345, 565),
        nose=(398, 700), nose_low=(362, 762), lip=(362, 835), mouthL=(650, 840), mouthR=(280, 820), mouth_low=(475, 1097),
        fang_tip=(570, 962), fang_root=(568, 885),
        cheekL_up=(1432, 1028), cheekL_low=(1350, 1170), cheekR_up=(68, 728), cheekR_low=(55, 830),
        earL=(1375, 530), earR=(375, 300), earL_top=(1365, 232), earR_top=(445, 100), chin=(600, 1222),
        bolt_low=(520, 540), bolt_notch=(545, 320), sign_ring=(1137, 1060), sign_end=(870, 875), hair1=(1118, 45), hair2=(1110, 153)),
}
TIPS = "cheek hair chin fang_tip _top".split()  # read as the nearest corner of the mesh, except the tops of eyes and bolts
V13 = {
    "Older": dict(
        eyeR_top=(-.192, 1.411), eyeR_out=(-.233, 1.350), eyeR_low=(-.217, 1.303), eyeR_in=(-.083, 1.312), irisR=(-.140, 1.346),
        eyeL_top=(.182, 1.408), eyeL_in=(.100, 1.304), irisL=(.200, 1.346),
        nose=(0, 1.262), nose_low=(0, 1.213), lip=(0, 1.118), mouthR=(-.183, 1.196), mouthL=(.162, 1.143), openL=(.112, 1.108), mouth_low=(-.008, .993),
        fang_tip=(-.125, 1.038), fang_root=(-.112, 1.129),
        cheekR_up=(-.535, 1.265), cheekR_low=(-.553, 1.177), cheekL_up=(.535, 1.265), cheekL_low=(.553, 1.177),
        earR=(-.32, 1.615), earL=(.32, 1.615), earR_top=(-.31, 1.765), earL_top=(.31, 1.765), chin=(0, .926),
        bolt1_top=(-.150, 1.583), bolt1_low=(-.043, 1.346), bolt2_top=(-.027, 1.575), bolt2_low=(.047, 1.354),
        sign_ring=(-.396, 1.183), sign_end=(-.246, 1.240), hair1=(.18, 1.83), hair2=(.255, 1.793)),
    "Younger": dict(
        eyeL_top=(.123, 1.133), eyeL_out=(.187, 1.077), eyeL_low=(.163, 1.007), eyeL_in=(.063, 1.070), irisL=(.118, 1.080),
        eyeR_top=(-.140, 1.135), eyeR_in=(-.079, 1.070), irisR=(-.140, 1.080),
        nose=(0, 1.000), nose_low=(0, .965), lip=(0, .919), mouthL=(.120, .942), mouthR=(-.110, .937), mouth_low=(0, .823),
        fang_tip=(.068, .872), fang_root=(.067, .917),
        cheekL_up=(.388, .988), cheekL_low=(.392, .922), cheekR_up=(-.388, .988), cheekR_low=(-.392, .922),
        earL=(.23, 1.25), earR=(-.23, 1.25), earL_top=(.22, 1.357), earR_top=(-.22, 1.357), chin=(0, .752),
        bolt_low=(-.002, 1.090), bolt_notch=(-.072, 1.170), sign_ring=(.300, .927), sign_end=(.237, 1.013), hair1=(.215, 1.392), hair2=(.205, 1.318)),
}


def art(body):
    """Landmarks in pixels of the full illustration."""
    (x0, y0), k = CROP[body]
    return {n: (x0 + x / k, y0 + y / k) for n, (x, y) in ART[body].items()}
