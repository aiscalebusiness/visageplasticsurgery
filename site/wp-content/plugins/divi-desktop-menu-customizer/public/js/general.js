(function($) {
  $(function() {
    /* insert header gradient overlay */
    var $chidmc_header_format = Chi_DMC_Gen_Options.chidmc_header_style,
      $chidmc_gradient_on_off = Chi_DMC_Gen_Options.chidmc_gradient_on_off,
      $chidmc_bg_image_on_off = Chi_DMC_Gen_Options.chidmc_bg_image_on_off,
      $chidmc_gradient_on_off_f = Chi_DMC_Gen_Options.chidmc_gradient_on_off_f,
      $chidmc_bg_image_on_off_f = Chi_DMC_Gen_Options.chidmc_bg_image_on_off_f;
    // if current header format is supported
    var $chidmc_supported_header =
      $chidmc_header_format === "left" || $chidmc_header_format === "centered"
        ? true
        : false;

    /* append primary header gradient overlay */
    if (
      $chidmc_supported_header === true &&
      ($chidmc_gradient_on_off === "enabled" ||
        $chidmc_bg_image_on_off === "enabled")
    ) {
      $("#main-header").append('<span class="chidmc_gradient"></span>');
    }
    /* append fixed header gradient overlay */
    if (
      $chidmc_supported_header === true &&
      ($chidmc_gradient_on_off_f === "enabled" ||
        $chidmc_bg_image_on_off_f === "enabled")
    ) {
      $("#main-header").append('<span class="chidmc_gradient_f"></span>');
    }

    // add/remove fixed class to/from #main-header when transparent nav enabled  
    $(window).on("scroll", function() {
      var scroll = $(window).scrollTop();

      if (
        scroll > 0 &&
        $("body").hasClass("et_transparent_nav") &&
        $("body").hasClass("chi_dmc") &&
        $("body").hasClass("et_fixed_nav")
      ) {
        $("#main-header").addClass("chidmc-fixed-header");
      } else {
        $("#main-header").removeClass("chidmc-fixed-header");
      }
    }); // end
  });
})(jQuery);
